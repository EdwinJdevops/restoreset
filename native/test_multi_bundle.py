import tempfile
import unittest
from pathlib import Path

import relate

from multi_bundle import create_bundle, experiment, import_bundle
from restoreset import build_store, graph_report


class SharedDependencyExperiment(unittest.TestCase):
    def test_shared_failure_and_counterfactual_against_application_reads(self):
        with tempfile.TemporaryDirectory() as tmp:
            results = experiment(Path(tmp) / 'run')
        expected = {
            'compatible': ['compatible', 'compatible', 'compatible'],
            'shared_corruption': ['contradicted', 'contradicted', 'compatible'],
            'unknown_inventory': ['unknown', 'unknown', 'compatible'],
            'changed_dependency': ['contradicted', 'compatible', 'compatible'],
        }
        for case, statuses in expected.items():
            apps = results[case]['apps']
            with self.subTest(case=case):
                self.assertEqual([r['status'] for r in apps.values()], statuses)
                self.assertTrue(all(r['baseline_agrees'] for r in apps.values()))
                for report in apps.values():
                    if report['status'] != 'unknown':
                        self.assertEqual(report['application_read'], report['status'] == 'compatible')
                if case == 'unknown_inventory':
                    self.assertTrue(all(r['application_read'] for r in apps.values()))
        for app in ('invoices', 'receipts'):
            broken = next(r for r in results['shared_corruption']['apps'][app]['checks'] if r['status'] == 'contradicted')
            self.assertEqual(broken['witness'][:2], [app, f'database:{app}'])
        catalog_paths = results['shared_corruption']['apps']['catalog']['checks']
        self.assertFalse(any('invoice.txt' in r['id'] for r in catalog_paths))

    def test_unknown_scope_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / 'bundle'
            create_bundle(directory, 'compatible')
            nodes, edges = import_bundle(directory)
            store = Path(tmp) / 'store.rl'
            build_store(store, nodes, edges)
            with self.assertRaises(ValueError):
                graph_report(store, 'not-an-app')

    def test_missing_known_flag_is_rejected_in_persisted_graph(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / 'bundle'
            create_bundle(directory, 'compatible')
            nodes, edges = import_bundle(directory)
            store = Path(tmp) / 'store.rl'
            build_store(store, nodes, edges)
            with relate.connect(str(store)) as db:
                db.execute("MATCH (a:Artifact {id:'database:invoices'}) REMOVE a.known")
            with self.assertRaises(ValueError):
                graph_report(store)


if __name__ == '__main__':
    unittest.main()
