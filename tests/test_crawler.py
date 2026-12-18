"""Tests for the crawler module.

They live with the crawler, in crawler/tests (run on their own with: python crawler/run_tests.py).
This file adds them to python -m unittest discover -s tests, so one command runs every test.
"""

import pkgutil

import crawler.tests


def load_tests(loader, tests, pattern):
    for module in pkgutil.iter_modules(crawler.tests.__path__):
        if module.name.startswith("test_"):
            tests.addTests(loader.loadTestsFromName(f"crawler.tests.{module.name}"))
    return tests
