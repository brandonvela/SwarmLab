"""Measure tracked source bytes from a Git tree, independently of the GitHub chart."""
from collections import Counter
from pathlib import PurePosixPath
from subprocess import check_output
import sys

LANGUAGES = {".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript",
             ".mjs": "JavaScript", ".html": "HTML", ".sh": "Shell"}


def measure(revision):
    records = check_output(["git", "ls-tree", "-r", "-l", "-z", revision], text=True)
    sizes = Counter()
    for record in records.split("\0"):
        if not record:
            continue
        metadata, name = record.split("\t", 1)
        path = PurePosixPath(name)
        if path.suffix in LANGUAGES:
            sizes[LANGUAGES[path.suffix]] += int(metadata.split()[-1])
    return sizes


if __name__ == "__main__":
    sizes = measure(sys.argv[1] if len(sys.argv) > 1 else "HEAD")
    for language, size in sizes.most_common():
        print(f"{language:<12} {size:>8,} bytes  {size/sizes.total():6.1%}")
