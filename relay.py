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
    site: str
    device: str

    @classmethod
    def read(cls, path):
        body = path.read_text(encoding="utf8")
        header, _, body = body.partition("\n")
        meta = re.fullmatch(r"<!-- site: (.+?) \| device: (.+?) -->", header)
        if not meta or not body.startswith("# "):
            raise ValueError(f"Missing site, device or heading in {path}")
        fields = dict(re.findall(r"^- (.*?): (.+)$", body, re.M))
        if not fields or any(not words(f) for f in fields):
            raise ValueError(f"No usable settings in {path}")
        return cls(path.stem, body.splitlines()[0][2:], fields, body, *meta.groups())


BOOKS = {p.stem: Book.read(p) for p in sorted((ROOT / "corpus").glob("*.md"))}
SITES = {b.site.lower() for b in BOOKS.values()}
INDEX = {k: Counter(words(b.body)) for k, b in BOOKS.items()}
MEAN = sum(c.total() for c in INDEX.values()) / len(INDEX)
DF = Counter(t for c in INDEX.values() for t in c)


def rank(query, enhanced, limit=3):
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
                boost = 4 if t in words(BOOKS[key].site) else 1.5
            total += boost * idf * 2.5 * counts[t] / (counts[t] + norm)
        return round(total, 5)

    pairs = [(k, score(k)) for k in INDEX]
    return sorted((p for p in pairs if p[1]), key=lambda p: -p[1])[:limit]


def sites_in(question, sites):
    """Prefer the longest matching site at each token position."""
    tokens = words(question)
    names = sorted(sites, key=lambda name: -len(words(name)))
    found = set()
    i = 0
    while i < len(tokens):
        for name in names:
            parts = words(name)
            if tokens[i:i + len(parts)] == parts:
                found.add(name)
                i += len(parts)
                break
        else:
            i += 1
    return found


# Include plausible out-of-inventory devices. Unknown nouns remain a limitation.
DEVICES = {w for b in BOOKS.values() for w in words(b.device)}
DEVICES.update("camera router thermostat badge reader microphone fan lock".split())
SETTINGS = {w for b in BOOKS.values() for f in b.fields for w in words(f)}


def conflict(query, book, field):
    subject = set(words(book.device))
    setting = set(words(field))
    terms = query - set(words(book.site))
    if (terms & DEVICES) - subject - setting:
        return "Device does not match this runbook."
    if (terms & SETTINGS) - subject - setting:
        return "Requested setting conflicts with the evidence."
    if not (terms - subject) & setting:
        return "Name a setting independently of the device."
    return None


def ask(question, mode="identity", generate=None):
    query = set(words(question))
    if mode not in {"bm25", "hybrid_raw"}:
        query = {ALIASES.get(t, t) for t in query}
    if mode in {"dense", "hybrid", "hybrid_raw"}:
        from dense import retrieve
        hits = retrieve(question, BOOKS, rank(set(words(question)), False, 10), mode)
    else:
        hits = rank(query, mode != "bm25")
    out = dict(hits=hits, claim=None, answer="Insufficient evidence.")
    if not hits:
        return out
    book = BOOKS[hits[0][0]]
    scores = Counter({f: len(query.intersection(words(f))) / len(words(f))
                      for f in book.fields})
    leaders = scores.most_common(2)
    field, best = leaders[0]
    second = leaders[1][1] if len(leaders) > 1 else 0
    if mode in {"guarded", "identity", "dense", "hybrid", "hybrid_raw"}:
        if sites_in(question, SITES) != {book.site.lower()}:
            return dict(out, answer="Specify one matching site.")
        if best < 0.5 or best == second:
            return dict(out, answer="Could not identify a unique setting.")
        if mode != "guarded":
            reason = conflict(query, book, field)
            if reason:
                return dict(out, answer=reason)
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
    parser.add_argument("--mode", choices=["bm25", "boosted", "guarded", "identity",
                                           "dense", "hybrid", "hybrid_raw"], default="identity")
    args = parser.parse_args()
    generator = None
    if args.flan:
        from neural import predict
        generator = predict
    result = ask(args.question, args.mode, generator)
    print(result["answer"])
    for key, score in result["hits"]:
        print(key, score, BOOKS[key].body)
