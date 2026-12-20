"""Post-hoc minimal pairs. Kept separate from the original 72 questions."""
from relay import ROOT, ask

PAIRS = [
    ("Studio", "light controller", "camera", "dimming delay", "R21", "4 minutes"),
    ("Dock", "gateway", "thermostat", "reconnect delay", "R05", "15 seconds"),
    ("Library", "air monitor", "projector", "CO2 sampling interval", "R02", "90 seconds"),
    ("Garden", "soil probe", "weather station", "moisture floor", "R18", "28 percent"),
    ("Vault", "door sensor", "scanner", "open alert delay", "R09", "10 seconds"),
    ("Annex", "power meter", "router", "demand window", "R22", "15 minutes"),
]


def main():
    lines = ["| Question | Expected | Guarded | Identity |", "|---|---|---|---|"]
    for site, device, wrong, field, doc, value in PAIRS:
        for name in (device, wrong):
            question = f"What is the {site} {name} {field}?"
            gold = [doc, field, value] if name == device else None
            cells = [question, value if gold else "Refuse"]
            for mode in ("guarded", "identity"):
                claim = ask(question, mode)["claim"]
                cells.append(("Pass" if claim == gold else "Miss") +
                             (" / " + claim[0] if claim else " / refused"))
            lines.append("| " + " | ".join(cells) + " |")
    report = "\n".join(lines) + "\n"
    print(report)
    (ROOT / "results" / "pairs.md").write_text(report, encoding="utf8")


if __name__ == "__main__":
    main()

