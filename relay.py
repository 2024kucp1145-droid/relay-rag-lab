"""Rank whole runbooks, select a setting and generate one cited claim."""
import argparse
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ALIASES = dict(group.split() for group in """
sample sampling
samples sampling
cadence interval
maximum ceiling
minimum floor
calibrated calibration
dim dimming
lights light
warn warning
diagnostics test
connection reconnect
retries reconnect
store buffer
overload load
""".strip().splitlines())


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


@dataclass(frozen=True)
class Book:
    id: str
    title: str
    fields: dict
    body: str

    @classmethod
    def read(cls, path):
        body = path.read_text(encoding="utf8")
        fields = dict(re.findall(r"^- (.*?): (.+)$", body, re.M))
        return cls(path.stem, body.splitlines()[0][2:], fields, body)


BOOKS = {p.stem: Book.read(p) for p in sorted((ROOT / "corpus").glob("*.md"))}
SITES = {words(b.title)[0] for b in BOOKS.values()}
INDEX = {k: Counter(words(b.body)) for k, b in BOOKS.items()}
MEAN = sum(c.total() for c in INDEX.values()) / len(INDEX)
DF = Counter(t for c in INDEX.values() for t in c)


def rank(query, enhanced):
    """BM25 with optional normalized vocabulary and site/title boosts."""
    def score(key):
        counts = INDEX[key]
        norm = 1.5 * (0.25 + 0.75 * counts.total() / MEAN)
        title = words(BOOKS[key].title)
        total = 0
        for t in sorted(query & counts.keys()):
            idf = math.log((len(INDEX) + 1) / (DF[t] + 0.5))
            boost = 1
            if enhanced and t in title:
                boost = 4 if t == title[0] else 1.5
            total += boost * idf * 2.5 * counts[t] / (counts[t] + norm)
        return round(total, 5)

    pairs = [(k, score(k)) for k in INDEX]
    return sorted((p for p in pairs if p[1]), key=lambda p: -p[1])[:3]


def ask(question, mode="guarded", generate=None):
    query = set(words(question))
    if mode != "bm25":
        query = {ALIASES.get(t, t) for t in query}
    hits = rank(query, mode != "bm25")
    out = dict(hits=hits, claim=None, answer="Insufficient evidence.")
    if not hits:
        return out
    book = BOOKS[hits[0][0]]
    scores = Counter({f: len(query.intersection(words(f))) / len(words(f))
                      for f in book.fields})
    (field, best), (_, second) = scores.most_common()
    if mode == "guarded":
        if query & SITES != {words(book.title)[0]}:
            return dict(out, answer="Specify one matching site.")
        if best < 0.5 or best == second:
            return dict(out, answer="Could not identify a unique setting.")
    value = generate(book, question, field) if generate else book.fields[field]
    if not value or value.lower() == "unknown":
        return out
    out["claim"] = [book.id, field, value]
    out["answer"] = f"The {field} for the {book.title} is {value}. [{book.id}]"
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("--flan", action="store_true")
    args = parser.parse_args()
    generator = None
    if args.flan:
        from neural import predict
        generator = predict
    result = ask(args.question, generate=generator)
    print(result["answer"])
    for key, score in result["hits"]:
        print(key, score, BOOKS[key].body)

