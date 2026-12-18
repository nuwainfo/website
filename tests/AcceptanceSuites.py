"""Run all acceptance modules against their correct site build mode."""

import argparse
from pathlib import Path
import sys
import unittest


class AcceptanceSuites:
    SNAPSHOT = ('tests.SnapshotTest', 'tests.CoreFlowTest',
                'tests.PublicSiteTest', 'tests.LegacyNavigationTest',
                'tests.ProductionTest')
    EDITORIAL = ('tests.EditorialBuildTest', 'tests.EditorialPaginationTest')
    MAINTENANCE = ('tests.MaintenanceTest',)

    @classmethod
    def verifyInventory(cls):
        directory = Path(__file__).resolve().parent
        discovered = {'tests.' + '.'.join(path.relative_to(directory).with_suffix('').parts)
                      for path in directory.rglob('*Test.py')}
        configured = cls.SNAPSHOT + cls.EDITORIAL + cls.MAINTENANCE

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
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--editorial', action='store_true', help='Test the optional editorial renderer')
    selection.add_argument('--maintenance', action='store_true', help='Test the capture maintenance tools')
    args = parser.parse_args()
    modules = (AcceptanceSuites.EDITORIAL if args.editorial else
               AcceptanceSuites.MAINTENANCE if args.maintenance else AcceptanceSuites.SNAPSHOT)
    sys.exit(0 if AcceptanceSuites.run(modules) else 1)
