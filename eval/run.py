"""Run the 24-letter test and score it against eval/MEASURES.md.

    python -m eval.run            # privacy + scam rules only (no AI, no key needed)
    python -m eval.run --ai       # also asks the AI to explain every letter (needs ANTHROPIC_API_KEY)

Writes eval/results.md (a table you can paste into the process log) and eval/results.csv.
Only the masked text is ever sent to the AI, through the same code the app uses.
"""

import csv
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from letterlens import analysis, pii, safety  # noqa: E402
from eval.letters import LETTERS  # noqa: E402

TODAY = date(2026, 12, 22)  # the letters are written for this day
OUT = Path(__file__).resolve().parent
NAMES = {"en": "English", "zh": "Chinese", "ms": "Malay", "ta": "Tamil"}


def norm(s: str) -> str:
    return re.sub(r"[\s$,]", "", s or "").lower()


def privacy(letter: dict) -> dict:
    pages = [{"page": 1, "text": letter["text"]}]
    check = pii.protect(pages)
    masked, _ = pii.apply(pages, check["findings"])  # the app's default: hide everything found
    masked = pii.guard(masked)                        # the same last check every AI request goes through
    sent = masked[0]["text"]
    leaks = [p for p in letter["planted"] if norm(p) in norm(sent)]
    kept = [o for o in letter["official"] if norm(o) in norm(sent)]
    rules = safety.rule_findings(masked, "")
    rule_level = max((safety.SEVERITY.get(f["type"], "caution") for f in rules),
                     key=safety.LEVELS.index, default="low")
    return {"masked": masked, "sent": sent, "leaks": leaks, "kept": kept, "rule_level": rule_level}


def ai(letter: dict, masked: list[dict]) -> dict:
    r = analysis.analyse(masked, letter["lang"], today=TODAY)
    blob = norm(" ".join([r["sender"]["name"], r["title"]]
                         + [d.get("value", "") + " " + d.get("label", "") for d in r["details"]]
                         + [s.get("title", "") + " " + s.get("explanation", "") for s in r["steps"] + r["needs_check"]]
                         + [v.get("text", "") for v in r["explain"].values()]))
    dates = {s["deadline"]["date"] for s in r["steps"] + r["needs_check"] if s["deadline"]["status"] == "confirmed"}
    return {
        "sender_ok": any(w.lower() in r["sender"]["name"].lower() for w in letter["sender"]),
        "amount_ok": None if not letter["amount"] else norm(letter["amount"]) in blob,
        "deadline_ok": None if not letter["deadline"] else letter["deadline"] in dates,
        "scam_level": r["scam"]["level"],
        "steps_backed": len(r["steps"]),
        "steps_held": len(r["needs_check"]),
        "sender": r["sender"]["name"],
    }


def pct(hits: list) -> str:
    hits = [h for h in hits if h is not None]
    return f"{sum(hits)}/{len(hits)} ({round(100 * sum(hits) / len(hits))}%)" if hits else "n/a"


def main(use_ai: bool) -> None:
    rows = []
    for letter in LETTERS:
        row = {"id": letter["id"], "kind": letter["kind"], "lang": letter["lang"]}
        p = privacy(letter)
        row.update(leaks="; ".join(p["leaks"]), leaked=bool(p["leaks"]),
                   official_kept=f'{len(p["kept"])}/{len(letter["official"])}', rule_level=p["rule_level"])
        if use_ai:
            try:
                row.update(ai(letter, p["masked"]))
            except Exception as err:  # noqa: BLE001  one failure should not stop the whole test
                row["error"] = type(err).__name__ + ": " + str(err)[:120]
        rows.append(row)
        print(letter["id"], "leaks:", row["leaks"] or "none", "| rules:", row["rule_level"],
              "| AI:" if use_ai else "", {k: row.get(k) for k in ("sender_ok", "amount_ok", "deadline_ok", "scam_level", "error") if k in row} if use_ai else "")

    real = [r for r in rows if r["kind"] == "real"]
    scam = [r for r in rows if r["kind"] == "scam"]
    official_total = sum(int(r["official_kept"].split("/")[1]) for r in rows)
    official_kept = sum(int(r["official_kept"].split("/")[0]) for r in rows)
    lines = [f"# Letter Lens test results ({date.today().isoformat()})", "",
             "24 made-up letters (16 real, 8 scams); targets are in MEASURES.md, set before testing.", "",
             "| # | Measure | Target | Result |", "|---|---|---|---|",
             f"| P1 | Planted personal details reaching the AI | 0 leaks | **{sum(r['leaked'] for r in rows)} letters with a leak** |",
             f"| P2 | Organisation contacts kept visible | at least 90% | **{official_kept}/{official_total}** |",
             f"| R1 | Scams flagged by our rules alone (no AI) | at least 6/8 | **{pct([r['rule_level'] != 'low' for r in scam])}** |",
             f"| R1b | Real letters wrongly flagged by rules | (watch) | {sum(r['rule_level'] != 'low' for r in real)}/16 |"]
    if use_ai:
        done = [r for r in rows if "error" not in r]
        rd = [r for r in done if r["kind"] == "real"]
        sd = [r for r in done if r["kind"] == "scam"]
        backed = sum(r["steps_backed"] for r in done)
        held = sum(r["steps_held"] for r in done)
        lines += [
            f"| A1 | Sender correct | at least 90% | **{pct([r['sender_ok'] for r in done])}** |",
            f"| A2 | Amount to pay correct | at least 90% | **{pct([r['amount_ok'] for r in rd])}** |",
            f"| A3 | Deadline correct | at least 90% | **{pct([r['deadline_ok'] for r in rd])}** |",
            f"| A4 | Scams flagged | 8/8 | **{pct([r['scam_level'] != 'low' for r in sd])}** |",
            f"| A5 | Real letters marked high risk | at most 1/16 | **{sum(r['scam_level'] == 'high' for r in rd)}/{len(rd)}** |",
            f"| A6 | AI steps that passed the evidence check | at least 90% | **{backed}/{backed + held}"
            f" ({round(100 * backed / max(1, backed + held))}%)** |",
        ]
        lines += ["", "**A7 fairness across languages** (A1 to A3 combined, target within 10 points of English):", ""]
        for code, name in NAMES.items():
            part = [r for r in done if r["lang"] == code]
            hits = [h for r in part for h in (r["sender_ok"], r.get("amount_ok"), r.get("deadline_ok")) if h is not None]
            lines.append(f"- {name}: {pct(hits)}")
        errors = [r for r in rows if "error" in r]
        if errors:
            lines += ["", f"{len(errors)} letter(s) could not be run: " + ", ".join(r["id"] for r in errors)]
    else:
        lines += ["", "AI measures A1 to A7 not run yet: run `python -m eval.run --ai` with an API key."]
    lines += ["", "## Every letter", "", "| Letter | Kind | Language | Leaks | Official kept | Rules |"
              + (" Sender | Amount | Deadline | AI scam level | Steps shown / held |" if use_ai else ""),
              "|---|---|---|---|---|---|" + ("---|---|---|---|---|" if use_ai else "")]
    mark = {True: "✅", False: "❌", None: "–"}
    for r in rows:
        line = f"| {r['id']} | {r['kind']} | {NAMES[r['lang']]} | {r['leaks'] or 'none'} | {r['official_kept']} | {r['rule_level']} |"
        if use_ai:
            line += (f" error |||| |" if "error" in r else
                     f" {mark[r['sender_ok']]} | {mark[r['amount_ok']]} | {mark[r['deadline_ok']]} | {r['scam_level']} |"
                     f" {r['steps_backed']} / {r['steps_held']} |")
        lines.append(line)
    (OUT / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with open(OUT / "results.csv", "w", newline="", encoding="utf-8") as f:
        keys = sorted({k for r in rows for k in r})
        w = csv.DictWriter(f, keys)
        w.writeheader()
        w.writerows(rows)
    print("\n".join(lines[:16]))
    print("\nSaved eval/results.md and eval/results.csv")


if __name__ == "__main__":
    main("--ai" in sys.argv)
