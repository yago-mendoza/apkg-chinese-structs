"""Read-only review of the live deck, its upcoming queue and possible mixed answers."""
import re
import sqlite3
import sys
import zipfile
from collections import Counter
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import anki


def package_fields(path):
    """Compare with the last build without opening Anki's own database."""
    with zipfile.ZipFile(path) as archive, closing(sqlite3.connect(":memory:")) as db:
        db.deserialize(archive.read("collection.anki2"))
        for (row,) in db.execute("SELECT flds FROM notes"):
            fields = dict(zip(anki.FIELDS, row.split("\x1f"), strict=True))
            yield fields["ExerciseID"], fields


def live_cards():
    ids = anki.anki_request("findCards", query=f'"deck:{anki.DECK_NAME}"')
    for offset in range(0, len(ids), 500):
        batch = ids[offset:offset + 500]
        cards = anki.anki_request("cardsInfo", cards=batch, fields=anki.SNAPSHOT_FIELDS)
        if {c["cardId"] for c in cards if c} != set(batch):
            raise RuntimeError("Incomplete Anki snapshot. Retry after sync.")
        for card in cards:
            yield card["fields"].get("ExerciseID", {}).get("value") or f"unknown:{card['cardId']}", card


def candidates(exercises):
    """Flag for human review. Spanish synonyms can express a single sense."""
    for ex in exercises:
        answer = ex.get("answer") or {}
        prompt = ex.get("prompt") or {}
        for side in (prompt, answer):
            if re.search(r"[/／]", str(side.get("pinyin") or "")):
                yield ex["id"], side["pinyin"]
        if ex["type"] in {"read", "produce", "listen", "tones", "charsound", "contrast"}:
            gloss = answer.get("meaning") or ""
            if re.search(r"[/／;；]|\(o:|\btambién significa\b", gloss) and not gloss.startswith("Sale en "):
                yield ex["id"], gloss
        question = prompt.get("text") or ""
        if re.search(r"«[^»]*[/／;；][^»]*»|(?:suena|significa|se lee|se pronuncia).*cada\b", question, re.I):
            yield ex["id"], prompt["text"]
        if re.search(r"[/／]", answer.get("short") or ""):
            yield ex["id"], answer["short"]


def main():
    entries, sentences, exercises = anki.load()
    expected = {ex["id"]: ex for ex in exercises}
    cards = list(live_cards())
    counts = Counter(key for key, _ in cards)
    print(f"{len(exercises)} exercises, {len(cards)} live cards")
    missing = expected.keys() - counts.keys()
    extra = counts.keys() - expected.keys()
    duplicates = {k for k, count in counts.items() if count > 1}
    for label, keys in (("Missing", missing), ("Extra", extra), ("Duplicate", duplicates)):
        print(label, len(keys), *sorted(keys))
    live = dict(cards)
    mismatches = 0
    built = set()
    for key, fields in package_fields(anki.APKG):
        built.add(key)
        if key in live:
            changed = [name for name, value in fields.items()
                       if live[key]["fields"].get(name, {}).get("value") != value]
            if changed:
                print("Different from package", key, *changed)
                mismatches += 1
    print("Field mismatches", mismatches)
    if built != expected.keys():
        print("Package IDs differ from source", *sorted(built ^ expected.keys()))
    queue = sorted((c["due"], k) for k, c in cards if c["queue"] == 0)
    positions = {key: i for i, (_, key) in enumerate(queue)}
    print("Upcoming new cards by position")
    for i, (_, key) in enumerate(queue[:200], 1):
        ex = expected.get(key, {})
        print(i, key, (ex.get("answer") or {}).get("hanzi", ""), (ex.get("prompt") or {}).get("text", ""))
    for warning in anki.everyday_order_warnings(entries, sentences, exercises, positions, limit=200, most=200):
        print(warning)
    print("Standalone reading positions and comparisons (new cards only)")
    for i, (_, key) in enumerate(queue, 1):
        ex = expected.get(key, {})
        if ex.get("type") == "read":
            print(i, key, ex["answer"].get("hanzi", ""))
        elif ex.get("type") == "nuance":
            print(i, key, ex["prompt"].get("text", ""))
    print("Review candidates, including possible synonyms")
    for key, value in candidates(exercises):
        print(positions[key] + 1 if key in positions else "-", key, value)
    return int(bool(missing or extra or duplicates or mismatches or built != expected.keys()
                    or len(expected) != len(exercises)))


if __name__ == "__main__":
    sys.exit(main())
