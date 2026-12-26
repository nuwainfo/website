"""Run all acceptance modules against their correct site build mode."""

import argparse
from pathlib import Path
import sys
import subprocess
import unittest


class AcceptanceSuites:
    SNAPSHOT = ('tests.SnapshotTest', 'tests.CoreFlowTest',
                'tests.PublicSiteTest', 'tests.LegacyNavigationTest',
                'tests.ProductionTest')
    EDITORIAL = ('tests.EditorialBuildTest', 'tests.EditorialPaginationTest')

    @classmethod
    def verifyInventory(cls):
        directory = Path(__file__).resolve().parent
        discovered = {'tests.' + '.'.join(path.relative_to(directory).with_suffix('').parts)
                      for path in directory.rglob('*Test.py')}
        configured = cls.SNAPSHOT + cls.EDITORIAL

        if len(configured) != len(set(configured)) or discovered != set(configured):
            raise ValueError(f'Acceptance suite inventory differs: unassigned={discovered - set(configured)}, '
                             f'missing={set(configured) - discovered}, or duplicate module')

        if list(directory.rglob('test_*.py')):
            raise ValueError('Acceptance modules must use the CamelCase *Test.py naming convention')

    @classmethod
    def run(cls, modules):
        cls.verifyInventory()

        suite = unittest.TestSuite()
        loader = unittest.TestLoader()

        for module in modules:
            tests = loader.loadTestsFromName(module)
            if not tests.countTestCases():
                raise ValueError(f'No tests discovered in {module}')

            suite.addTests(tests)

        result = unittest.TextTestRunner(verbosity=2).run(suite)

        return result.wasSuccessful()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Run a complete Nuwa website acceptance suite')
    parser.add_argument('--editorial', action='store_true', help='Test the optional editorial renderer')
    args = parser.parse_args()
    if not args.editorial:
        subprocess.run([sys.executable, '-m', 'tools.audit_static_assets'], check=True)

    modules = AcceptanceSuites.EDITORIAL if args.editorial else AcceptanceSuites.SNAPSHOT
    sys.exit(0 if AcceptanceSuites.run(modules) else 1)
