"""Offline benchmark. Labels are read only here, after retrieval code loads."""
import argparse
import csv
import json
from relay import ROOT, BOOKS, ask


def supported(claim, hits):
    if not claim:
        return None
    doc, field, value = claim
    return doc in dict(hits) and BOOKS[doc].fields.get(field) == value


def run(question, mode, generator):
    gold = question["doc"]
    result = ask(question["question"], mode, generator)
    hits, claim = result["hits"], result["claim"]
    ids = [key for key, _ in hits]
    return dict(**question, **result,
                hit1=gold in ids[:1] if gold else None,
                hit3=gold in ids if gold else None,
                faithful=supported(claim, hits),
                correct=claim == [gold, question["field"], question["value"]]
                if gold else claim is None)


def summary(rows):
    known = [r for r in rows if r["doc"]]
    unknown = [r for r in rows if not r["doc"]]

    def rate(group, key):
        values = [r[key] for r in group if r[key] is not None]
        if not values:
            return "n/a"
        return f"{sum(values)}/{len(values)} ({sum(values)/len(values):.1%})"

    return [rate(known, "hit1"), rate(known, "hit3"), rate(rows, "faithful"),
            rate(known, "correct"), rate(unknown, "correct")]


def main(neural=False, vectors=False):
    folder = ROOT / "results"
    folder.mkdir(exist_ok=True)
    with (ROOT / "questions.csv").open(encoding="utf8") as f:
        data = list(csv.DictReader(f))
    modes = {"bm25": None, "boosted": None, "guarded": None, "identity": None}
    if vectors:
        modes.update(dense=None, hybrid=None, hybrid_raw=None)
    if neural:
        from functools import partial
        from neural import predict
        modes = {"flan": predict, "focused": partial(predict, focused=True)}
    table = ["| Split | Mode | Hit@1 | Hit@3 | Faithful | Exact | Refusal |",
             "|---|---|---|---|---|---|---|"]
    for mode, generate in modes.items():
        rows = [run(q, "guarded" if generate else mode, generate) for q in data]
        (folder / f"{mode}.json").write_text(json.dumps(rows, indent=2), encoding="utf8")
        for split in ["dev", "test"]:
            scores = summary([r for r in rows if r["split"] == split])
            table.append("| " + " | ".join([split, mode, *scores]) + " |")
    report = "\n".join(table) + "\n"
    print(report)
    (folder / ("flan.md" if neural else "comparison.md" if vectors else "scores.md")).write_text(report, encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--vectors", action="store_true")
    group.add_argument("--flan", action="store_true")
    args = parser.parse_args()
    main(args.flan, args.vectors)
