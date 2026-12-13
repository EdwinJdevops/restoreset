"""Seed four synthetic documents through the pinned Paperless Django models."""
import argparse
import hashlib
import json
from pathlib import Path


def main(output):
    import django
    django.setup()
    from django.conf import settings
    from django.core.management import call_command
    from django.db import connection
    from documents.models import Document
    from paperless import version
    from PIL import Image

    call_command('migrate', interactive=False, verbosity=0)
    algorithm = {'2.20.15': 'md5', '3.6.0': 'sha256'}[version.__full_version_str__]
    for directory in (settings.ORIGINALS_DIR, settings.ARCHIVE_DIR, settings.THUMBNAIL_DIR):
        directory.mkdir(parents=True, exist_ok=True)
    records = []
    for number in range(1, 5):
        content = f'Synthetic backend export document {number}.\n'.encode()
        digest = hashlib.new(algorithm, content).hexdigest()
        document = Document.objects.create(title=f'Backend document {number}', content=content.decode(),
                                           checksum=digest, mime_type='text/plain')
        Document.objects.filter(pk=document.pk).update(filename=f'backend-{number}.txt')
        document.refresh_from_db()
        document.source_path.write_bytes(content)
        Image.new('RGB', (16, 16), 'white').save(document.thumbnail_path, 'WEBP')
        records.append({'id': document.pk, 'filename': document.filename, 'checksum': digest})
    with connection.cursor() as cursor:
        cursor.execute('SELECT version()' if connection.vendor == 'postgresql' else 'SELECT sqlite_version()')
        backend_version = cursor.fetchone()[0]
    output.write_text(json.dumps({'paperless_version': version.__full_version_str__, 'backend': connection.vendor,
                                  'backend_version': backend_version, 'checksum_algorithm': algorithm,
                                  'documents': records}, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    main(parser.parse_args().output)
