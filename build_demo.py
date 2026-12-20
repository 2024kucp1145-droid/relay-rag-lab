"""Export public runbooks and recorded traces. No model weights or credentials."""
from dataclasses import asdict
import json
from relay import ROOT, BOOKS, ALIASES, DEVICES, SETTINGS

modes = "bm25 boosted guarded identity dense hybrid hybrid_raw flan focused".split()
runs = {m: json.loads((ROOT / "results" / f"{m}.json").read_text()) for m in modes}
questions = [r["question"] for r in runs["identity"]]
assert all([r["question"] for r in rows] == questions for rows in runs.values())
data = dict(books=[asdict(b) for b in BOOKS.values()], aliases=ALIASES,
            devices=sorted(DEVICES), settings=sorted(SETTINGS), runs=runs)
(ROOT / "docs" / "data.json").write_text(json.dumps(data, separators=(",", ":")), encoding="utf8")

