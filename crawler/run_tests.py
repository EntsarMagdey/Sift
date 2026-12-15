"""Run ALL tests:   py run_tests.py   (no internet is used)"""
import os
import sys
import unittest

project_folder = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(project_folder))

suite = unittest.defaultTestLoader.discover(
    os.path.join(project_folder, "tests"), top_level_dir=os.path.dirname(project_folder))
result = unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
