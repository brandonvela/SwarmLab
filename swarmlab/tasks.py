"""Reference answers for the 20 coding tasks. Model code never runs here."""
from collections import Counter
from itertools import accumulate, groupby, zip_longest
import json
from pathlib import Path
import re
from statistics import median

DATA = Path(__file__).resolve().parents[1] / "benchmarks"


def load_tasks(extended=True):
    """Return a fresh mapping of name to [instruction, public examples, hidden tests]."""
    filename = "tasks.json" if extended else "original.json"
    return json.loads((DATA / filename).read_text())


def intervals(pairs):
    merged = []
    for start, end in sorted(pairs):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(end, merged[-1][1])
        else:
            merged.append([start, end])
    return merged


def inventory(events):
    totals = Counter()
    for event in events:
        totals[event["sku"]] += event["qty"]
    return [[sku, total] for sku, total in totals.items()]


def versions(pair):
    left, right = (map(int, text.split(".")) for text in pair)
    for a, b in zip_longest(left, right, fillvalue=0):
        if a != b:
            return 1 if a > b else -1
    return 0


def windows(data):
    values, size = data["values"], data["k"]
    totals = []
    running = 0
    for index, value in enumerate(values):
        running += value
        if index >= size:
            running -= values[index - size]
        if index + 1 >= size:
            totals.append(running)
    return totals


def dedupe(numbers):
    return list(dict.fromkeys(numbers))


def singleton(numbers):
    counts = Counter(numbers)
    return next((n for n in numbers if counts[n] == 1), None)


def runs(numbers):
    return [[value, len(list(group))] for value, group in groupby(numbers)]


def normalize_path(text):
    parts = []
    for part in text.split("/"):
        if part == "..":
            if parts:
                parts.pop()
        elif part not in ("", "."):
            parts.append(part)
    return "/" + "/".join(parts)


def duration(seconds):
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}"


def brackets(text):
    closing = {"(": ")", "[": "]", "{": "}"}
    stack = []
    for char in text:
        if char in closing:
            stack.append(closing[char])
        elif char in closing.values() and (not stack or stack.pop() != char):
            return False
    return not stack


def chunks(data):
    items, size = data["items"], data["size"]
    return [items[i:i + size] for i in range(0, len(items), size)]


def rotate(data):
    items = data["items"]
    if not items:
        return []
    offset = data["k"] % len(items)
    return items[-offset:] + items[:-offset]


def intersection(pair):
    right = set(pair[1])
    return [value for value in dedupe(pair[0]) if value in right]


def ipv4(address):
    parts = address.split(".")
    return len(parts) == 4 and all(
        re.fullmatch(r"0|[1-9][0-9]{0,2}", part) and int(part) <= 255 for part in parts
    )


REFERENCES = {
    "intervals": intervals,
    "inventory": inventory,
    "versions": versions,
    "windows": windows,
    "dedupe": dedupe,
    "median": lambda values: median(values) if values else None,
    "runs": runs,
    "balances": lambda values: list(accumulate(values)),
    "singleton": singleton,
    "slug": lambda text: "-".join(text.lower().split()),
    "words": lambda text: len(set(text.lower().split())),
    "initials": lambda text: "".join(word[0].upper() for word in text.split()),
    "path": normalize_path,
    "duration": duration,
    "brackets": brackets,
    "chunks": chunks,
    "rotate": rotate,
    "intersection": intersection,
    "pagination": lambda pair: -(-pair[0] // pair[1]),
    "ipv4": ipv4,
}
