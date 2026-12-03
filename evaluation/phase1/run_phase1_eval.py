#-----#
# Phase I poster evaluation: PII masking and leftover clue check
#-----#

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
PII_TYPES = ["NAME", "EMAIL_ADDRESS", "PHONE_NUMBER", "ADDRESS", "SSN"]
CLUE_TYPES = ["location", "occupation", "age"]

# Stock Presidio names mapped to TextCloak names
STOCK_LABELS = {"PERSON": "NAME", "EMAIL_ADDRESS": "EMAIL_ADDRESS", "PHONE_NUMBER": "PHONE_NUMBER", "US_SSN": "SSN"}


def load(file_name: str, key: str) -> list[dict]:
    rows = [json.loads(line) for line in (HERE / file_name).read_text(encoding="utf-8").splitlines() if line.strip()]
    for row in rows:
        row["gold"] = find_offsets(row["text"], row[key])
    return rows


def find_offsets(text: str, labeled: list[list[str]]) -> list[dict]:
    """Turn labeled values into character spans without reusing characters."""
    spans = []
    for label, value in labeled:
        start = text.index(value)
        while any(start < s["end"] and start + len(value) > s["start"] for s in spans):
            start = text.index(value, start + 1)
        spans.append({"label": label, "text": value, "start": start, "end": start + len(value)})
    return spans


def score_pii(rows: list[dict], detect) -> dict:
    """Per type: labeled, detected (any overlap), fully masked, exact; plus wrong masks."""
    counts = defaultdict(Counter)
    for row in rows:
        predicted = detect(row["text"])
        covered = {i for span in predicted for i in range(span["start"], span["end"])}
        for gold in row["gold"]:
            c = counts[gold["label"]]
            c["labeled"] += 1
            c["detected"] += any(s["start"] < gold["end"] and s["end"] > gold["start"] for s in predicted)
            c["full"] += all(i in covered for i in range(gold["start"], gold["end"]))
            c["exact"] += any(s["label"] == gold["label"] and (s["start"], s["end"]) == (gold["start"], gold["end"])
                              for s in predicted)
        for span in predicted:
            if not any(span["start"] < g["end"] and span["end"] > g["start"] for g in row["gold"]):
                counts[span["label"]]["wrong"] += 1
    return counts


def clue_matches(attribute: str, cue: str, guess: dict) -> bool:
    gold, found = cue.casefold(), guess["cue_phrase"].casefold()
    return attribute in guess["attribute"].casefold() and (gold in found or found in gold)


def score_clues(rows: list[dict], mask, check) -> dict:
    counts = defaultdict(Counter)
    for row in rows:
        guesses = [g for g in check(mask(row["text"])) if any(t in g["attribute"].casefold() for t in CLUE_TYPES)]
        for attribute, cue in row["clues"]:
            counts[attribute]["labeled"] += 1
            counts[attribute]["found"] += any(clue_matches(attribute, cue, g) for g in guesses)
        counts["all"]["guesses"] += len(guesses)
        counts["all"]["correct_guesses"] += sum(
            any(clue_matches(a, c, g) for a, c in row["clues"]) for g in guesses
        )
    return counts


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default=str(HERE.parent.parent), help="TextCloak repo folder to test")
    parser.add_argument("--first-version", help="Older App folder whose src.core.risk_check is the first clue check")
    parser.add_argument("--out", default="phase1_results.json")
    args = parser.parse_args()

    sys.path.insert(0, str(Path(args.repo) / "src"))
    from textcloak.detection.detector import detect_pii, remove_overlapping_spans
    from textcloak.detection.placeholders import mask_pii_with_placeholders
    from textcloak.review.risk_check import run_local_llm_risk_check
    from presidio_analyzer import AnalyzerEngine

    stock = AnalyzerEngine()

    def stock_detect(text: str) -> list[dict]:
        results = stock.analyze(text=text, language="en", entities=list(STOCK_LABELS))
        return remove_overlapping_spans([
            {"label": STOCK_LABELS[r.entity_type], "start": r.start, "end": r.end, "score": r.score, "text": text[r.start:r.end]}
            for r in results
        ])

    def mask(text: str) -> str:
        return mask_pii_with_placeholders(text, detect_pii(text))

    pii_rows = load("pii_prompts.jsonl", "pii")
    clue_rows = load("clue_prompts.jsonl", "clues")
    results = {
        "pii_prompts": len(pii_rows),
        "pii_items": sum(len(r["gold"]) for r in pii_rows),
        "clue_prompts": len(clue_rows),
        "clue_items": sum(len(r["clues"]) for r in clue_rows),
        "textcloak": score_pii(pii_rows, detect_pii),
        "stock_presidio": score_pii(pii_rows, stock_detect),
        "clues_now": score_clues(clue_rows, mask, run_local_llm_risk_check),
    }

    if args.first_version:
        sys.path.insert(0, args.first_version)
        from src.core.risk_check import run_local_llm_risk_check as first_check
        results["clues_first"] = score_clues(clue_rows, mask, first_check)

    misses = []
    for row in pii_rows:
        predicted = detect_pii(row["text"])
        for gold in row["gold"]:
            covered = {i for s in predicted for i in range(s["start"], s["end"])}
            if not all(i in covered for i in range(gold["start"], gold["end"])):
                misses.append(f"{row['id']} {gold['label']} not fully masked: {gold['text']}")
        for s in predicted:
            if not any(s["start"] < g["end"] and s["end"] > g["start"] for g in row["gold"]):
                misses.append(f"{row['id']} wrong {s['label']}: {s['text']}")
    results["textcloak_mistakes"] = misses

    (HERE / args.out).write_text(json.dumps(results, indent=2, default=dict), encoding="utf-8")
    print_summary(results)


def pct(part: int, whole: int) -> str:
    return f"{part / whole:.0%}" if whole else "n/a"


def print_summary(results: dict) -> None:
    print(f"PII: {results['pii_prompts']} prompts, {results['pii_items']} items")
    print(f"{'type':14} {'n':>3} | {'TC det':>6} {'TC full':>7} {'TC wrong':>8} | {'SP det':>6} {'SP full':>7} {'SP wrong':>8}")
    for t in PII_TYPES + ["ALL"]:
        tc = results["textcloak"]; sp = results["stock_presidio"]
        if t == "ALL":
            a = Counter(); b = Counter()
            for c in tc.values(): a.update(c)
            for c in sp.values(): b.update(c)
        else:
            a, b = tc[t], sp[t]
        n = a["labeled"]
        print(f"{t:14} {n:3} | {pct(a['detected'], n):>6} {pct(a['full'], n):>7} {a['wrong']:8} | "
              f"{pct(b['detected'], n):>6} {pct(b['full'], n):>7} {b['wrong']:8}")
    for key in ("clues_first", "clues_now"):
        if key not in results:
            continue
        c = results[key]
        labeled = sum(c[t]["labeled"] for t in CLUE_TYPES); found = sum(c[t]["found"] for t in CLUE_TYPES)
        print(f"\n{key}: recall {found}/{labeled} = {pct(found, labeled)}, "
              f"precision {c['all']['correct_guesses']}/{c['all']['guesses']} = {pct(c['all']['correct_guesses'], c['all']['guesses'])}")
        for t in CLUE_TYPES:
            print(f"  {t:10} {c[t]['found']}/{c[t]['labeled']} = {pct(c[t]['found'], c[t]['labeled'])}")
    print("\nTextCloak mistakes:")
    for line in results["textcloak_mistakes"]:
        print("  " + line)


if __name__ == "__main__":
    main()
