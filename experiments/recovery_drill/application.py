"""Exercise pinned Paperless ingestion, import and authenticated download views."""
import argparse
import hashlib
import json
import logging
from pathlib import Path
import shutil
import sys


def main(args):
    import django
    django.setup()
    from django.conf import settings
    from django.contrib.auth.models import User
    from django.core.management import call_command
    from django.db import connection
    from django.test import Client, override_settings
    from documents.models import Document
    from paperless import version

    if version.__full_version_str__ != '3.6.0':
        raise ValueError('the application drill requires Paperless 3.6.0')
    for directory in (settings.INDEX_DIR, settings.ORIGINALS_DIR, settings.ARCHIVE_DIR, settings.THUMBNAIL_DIR):
        directory.mkdir(parents=True, exist_ok=True)
    if args.action == 'serve':
        from django.core.wsgi import get_wsgi_application
        from rest_framework.authtoken.models import Token
        from wsgiref.simple_server import make_server
        token = sys.stdin.readline().strip()
        if len(token) != 40:
            raise ValueError('a private 40-character test token is required on stdin')
        Token.objects.filter(user__username='drill-operator').delete()
        Token.objects.create(user=User.objects.get(username='drill-operator'), key=token)
        with override_settings(ALLOWED_HOSTS=['127.0.0.1']):
            with make_server('127.0.0.1', 0, get_wsgi_application()) as server:
                ready = args.result.with_suffix('.tmp')
                ready.write_text(json.dumps({'port': server.server_port, 'listen': '127.0.0.1'}) + '\n')
                ready.replace(args.result)
                server.serve_forever()
        return
    with override_settings(CELERY_TASK_ALWAYS_EAGER=True, CELERY_TASK_EAGER_PROPAGATES=True,
                           CELERY_BROKER_URL='memory://', CELERY_RESULT_BACKEND='cache+memory://'):
        from paperless.celery import app
        app.conf.update(task_always_eager=True, task_eager_propagates=True,
                        broker_url='memory://', result_backend='cache+memory://')
        if args.action in ('ingest', 'import'):
            call_command('migrate', interactive=False, verbosity=0)
        if args.action == 'ingest':
            from documents.data_models import ConsumableDocument, DocumentMetadataOverrides, DocumentSource
            from documents.tasks import consume_file
            operator = User.objects.create(username='drill-operator', is_superuser=True, is_staff=True)
            operator.set_unusable_password()
            operator.save(update_fields=['password'])
            manifest = json.loads(args.corpus_manifest.read_text())
            for row in manifest['documents']:
                source = args.corpus / row['filename']
                if hashlib.sha256(source.read_bytes()).hexdigest() != row['sha256']:
                    raise ValueError('corpus digest differs from the recorded source')
                supplied = settings.CONSUMPTION_DIR / row['filename']
                shutil.copy2(source, supplied)
                consume_file.run(input_doc=ConsumableDocument(source=DocumentSource.ConsumeFolder, original_file=supplied),
                                 overrides=DocumentMetadataOverrides(title=row['id'], owner_id=operator.pk))
        elif args.action == 'import':
            call_command('document_importer', str(args.export), no_progress_bar=True)
        elif args.action == 'export':
            call_command('document_exporter', str(args.export), use_folder_prefix=True, no_progress_bar=True)
        sanity = None
        if args.action == 'sanity':
            from documents.sanity_checker import check_sanity
            messages = check_sanity()
            captured = [{'document': pk, 'level': msg['level'], 'message': str(msg['message'])}
                        for pk, rows in messages.iter_messages() for msg in rows]
            sanity = {'has_error': messages.has_error, 'document_error_count': messages.document_error_count,
                      'error_document_ids': sorted({row['document'] for row in captured if row['document'] is not None and row['level'] >= logging.ERROR}),
                      'messages': captured}
        client = Client(raise_request_exception=False)
        client.force_login(User.objects.get(username='drill-operator'))
        documents = []
        with override_settings(ALLOWED_HOSTS=['testserver']):
            for document in Document.objects.order_by('pk'):
                responses = {}
                for endpoint in ('download', 'thumb'):
                    response = client.get(f'/api/documents/{document.pk}/{endpoint}/')
                    body = b''.join(response.streaming_content) if response.streaming else response.content
                    responses[endpoint] = {'status': response.status_code, 'bytes': len(body),
                                           'sha256': hashlib.sha256(body).hexdigest()}
                    response.close()
                documents.append({'id': document.pk, 'title': document.title, 'filename': document.filename,
                                  'expected_sha256': document.checksum, 'page_count': document.page_count,
                                  'content_characters': len(document.content),
                                  'content_sha256': hashlib.sha256(document.content.encode()).hexdigest(), 'responses': responses})
        args.result.write_text(json.dumps({'paperless_version': version.__full_version_str__, 'action': args.action,
                                           'database_backend': connection.vendor, 'request_transport': 'Django authenticated test client',
                                           'consumption_mode': 'synchronous consume_file.run' if args.action == 'ingest' else None,
                                           'background_configuration': 'in-memory Celery and channel transports',
                                           'sanity': sanity, 'documents': documents}, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('ingest', 'import', 'export', 'probe', 'serve', 'sanity'))
    parser.add_argument('--corpus', type=Path)
    parser.add_argument('--corpus-manifest', type=Path)
    parser.add_argument('--export', type=Path)
    parser.add_argument('--result', type=Path, required=True)
    main(parser.parse_args())
