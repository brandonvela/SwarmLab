"""Compatibility entry point for the original GitHub Actions workflow."""


def load_tests(loader, tests, pattern):
    return loader.discover("tests", top_level_dir=".")
