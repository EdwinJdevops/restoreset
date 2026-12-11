"""The initial release can be replaced only with its recognized untouched asset."""
import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location('publication',Path(__file__).resolve().parents[1]/'scripts/publish_release.py')
publication=importlib.util.module_from_spec(spec);spec.loader.exec_module(publication)

class PublicationTests(unittest.TestCase):
    def test_replacement_requires_exact_initial_release_and_zero_downloads(self):
        release={'tag_name':publication.TAG,'target_commitish':publication.INITIAL_COMMIT,'immutable':False,'assets':[{'name':'restoreset_evidence-0.1.1-py3-none-any.whl','digest':publication.INITIAL_DIGEST,'download_count':0}]}
        self.assertTrue(publication.replacement_allowed(release,publication.INITIAL_COMMIT))
        for key,value in [('download_count',1),('digest','sha256:wrong'),('name','other.whl')]:
            changed={**release,'assets':[{**release['assets'][0],key:value}]}
            self.assertFalse(publication.replacement_allowed(changed,publication.INITIAL_COMMIT))
        self.assertFalse(publication.replacement_allowed({**release,'immutable':True},publication.INITIAL_COMMIT))
        self.assertFalse(publication.replacement_allowed(release,'different-tag-target'))
        self.assertFalse(publication.replacement_allowed({**release,'target_commitish':'different-commit'},publication.INITIAL_COMMIT))
