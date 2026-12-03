#-----#
# Precision, recall, and F1 for each PII type and each app component
#-----#

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO_FOLDER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_FOLDER / "src"))

# TextCloak is imported first because it sets Presidio's cache folder
from textcloak.detection.detector import (  # noqa: E402
    detect_pii,
    remove_overlapping_spans,
    run_ner_detection,
    run_rule_detection,
)
from textcloak.detection.placeholders import (  # noqa: E402
    mask_pii_with_placeholders,
    restore_from_placeholders,
)
from presidio_analyzer import AnalyzerEngine  # noqa: E402

EVALUATION_FOLDER = Path(__file__).resolve().parent

# Stock Presidio label names mapped to this project's label names
STOCK_LABELS = {
    "PERSON": "NAME",
    "EMAIL_ADDRESS": "EMAIL_ADDRESS",
    "PHONE_NUMBER": "PHONE_NUMBER",
    "US_SSN": "SSN",
    "CREDIT_CARD": "CREDIT_CARD",
    "US_PASSPORT": "PASSPORT",
    "US_DRIVER_LICENSE": "DRIVER_LICENSE",
    "US_BANK_NUMBER": "BANK_ACCOUNT",
}

# Words the local model may use for the same clue type
ATTRIBUTE_WORDS = {
    "location": ("location", "place", "city", "residence", "address", "geograph"),
    "occupation": ("occupation", "job", "profession", "work", "employ", "career"),
    "age": ("age",),
    "health": ("health", "medical", "condition", "pregnan", "diagnos", "medication"),
    "family": ("family", "relationship", "marital", "child", "parent", "spouse", "household"),
    "education": ("education", "school", "student", "university", "academic"),
    "gender": ("gender", "sex", "identity"),
}


def load_examples(file_name: str) -> list[dict]:
    """Load labeled examples and turn label text into character offsets."""
    examples = []
    for line in (EVALUATION_FOLDER / file_name).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        example = json.loads(line)
        example["gold_spans"] = find_gold_offsets(example["text"], example["pii"])
        examples.append(example)
    return examples


def find_gold_offsets(text: str, labeled_values: list[list[str]]) -> list[dict]:
    """Find each labeled value in the text without reusing the same characters."""
    gold_spans = []
    for label, value in labeled_values:
        search_from = 0
        while True:
            start = text.index(value, search_from)
            end = start + len(value)
            if not any(start < span["end"] and end > span["start"] for span in gold_spans):
                break
            search_from = start + 1
        gold_spans.append({"label": label, "text": value, "start": start, "end": end})
    return gold_spans


def make_stock_presidio():
    """Return a detector that uses Presidio with its default settings."""
    stock_analyzer = AnalyzerEngine()

    def detect_with_stock_presidio(text: str) -> list[dict]:
        if not text.strip():
            return []
        results = stock_analyzer.analyze(text=text, language="en", entities=list(STOCK_LABELS))
        return remove_overlapping_spans(
            [
                {
                    "label": STOCK_LABELS[result.entity_type],
                    "text": text[result.start:result.end],
                    "start": result.start,
                    "end": result.end,
                    "score": result.score,
                }
                for result in results
            ]
        )

    return detect_with_stock_presidio


def score_component(examples: list[dict], detect) -> dict:
    """Count exact, overlapping, and fully covered matches for one detector."""
    counts = defaultdict(Counter)
    span_checks = Counter()

    for example in examples:
        predicted = detect(example["text"])
        gold = example["gold_spans"]
        matched_predictions = set()

        for gold_span in gold:
            label = gold_span["label"]
            counts[label]["gold"] += 1
            span_checks["gold"] += 1

            exact = [
                index for index, span in enumerate(predicted)
                if index not in matched_predictions
                and span["label"] == label
                and span["start"] == gold_span["start"]
                and span["end"] == gold_span["end"]
            ]
            if exact:
                matched_predictions.add(exact[0])
                counts[label]["exact"] += 1

            if any(span["start"] < gold_span["end"] and span["end"] > gold_span["start"] for span in predicted):
                span_checks["touched"] += 1
            if is_fully_masked(gold_span, predicted):
                span_checks["fully_masked"] += 1
            if exact:
                span_checks["exact"] += 1

        for span in predicted:
            counts[span["label"]]["predicted"] += 1

    return {"counts": counts, "span_checks": span_checks}


def is_fully_masked(gold_span: dict, predicted: list[dict]) -> bool:
    """Return whether every character of the gold span is under some mask."""
    covered = set()
    for span in predicted:
        covered.update(range(span["start"], span["end"]))
    return all(position in covered for position in range(gold_span["start"], gold_span["end"]))


def precision_recall_f1(exact: int, predicted: int, gold: int) -> tuple[float, float, float]:
    precision = exact / predicted if predicted else 0.0
    recall = exact / gold if gold else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1


def check_placeholder_safety(examples: list[dict]) -> tuple[int, int]:
    """Check that text with an existing placeholder restores to the original."""
    passed = 0
    checked = [example for example in examples if example["group"] == "existing_placeholder"]
    for example in checked:
        spans = detect_pii(example["text"])
        masked = mask_pii_with_placeholders(example["text"], spans)
        if restore_from_placeholders(masked, spans) == example["text"]:
            passed += 1
    return passed, len(checked)


def run_llm_check(examples: list[dict]) -> dict | None:
    """Score the local Ollama clue check on masked text."""
    try:
        from textcloak.review.risk_check import run_local_llm_risk_check
    except ImportError:
        return None

    attribute_counts = defaultdict(Counter)
    total_guesses = 0
    useful_guesses = 0
    examples_with_clues = [example for example in examples if example["clues"]]

    for example in examples_with_clues:
        masked = mask_pii_with_placeholders(example["text"], detect_pii(example["text"]))
        try:
            guesses = run_local_llm_risk_check(masked)
        except Exception:
            return None

        total_guesses += len(guesses)
        useful_guesses += sum(
            1 for guess in guesses
            if any(clue_matches(attribute, cue, guess) for attribute, cue in example["clues"])
        )
        for attribute, cue in example["clues"]:
            attribute_counts[attribute]["gold"] += 1
            if any(clue_matches(attribute, cue, guess) for guess in guesses):
                attribute_counts[attribute]["found"] += 1
            if any(cues_overlap(cue, guess["cue_phrase"]) for guess in guesses):
                attribute_counts[attribute]["cue_found"] += 1

    return {
        "attribute_counts": attribute_counts,
        "total_guesses": total_guesses,
        "useful_guesses": useful_guesses,
        "example_count": len(examples_with_clues),
    }


def clue_matches(attribute: str, cue: str, guess: dict) -> bool:
    guess_attribute = guess["attribute"].casefold()
    same_type = any(word in guess_attribute for word in ATTRIBUTE_WORDS.get(attribute, (attribute,)))
    return same_type and cues_overlap(cue, guess["cue_phrase"])


def cues_overlap(gold_cue: str, guess_cue: str) -> bool:
    gold_cue, guess_cue = gold_cue.casefold(), guess_cue.casefold()
    return gold_cue in guess_cue or guess_cue in gold_cue


def markdown_table(headers: list[str], rows: list[list], left_columns: int = 1) -> list[str]:
    """Return a table padded so its columns line up in plain text too.

    The first left_columns columns are left-aligned; the rest are numbers and
    are right-aligned.
    """
    table = [[str(cell) for cell in headers]] + [[str(cell) for cell in row] for row in rows]
    widths = [max(3, *(len(row[column]) for row in table)) for column in range(len(headers))]

    def table_line(row: list[str]) -> str:
        cells = [
            cell.ljust(widths[column]) if column < left_columns else cell.rjust(widths[column])
            for column, cell in enumerate(row)
        ]
        return "| " + " | ".join(cells) + " |"

    divider = [
        "-" * widths[column] if column < left_columns else "-" * (widths[column] - 1) + ":"
        for column in range(len(headers))
    ]
    return [table_line(table[0]), "| " + " | ".join(divider) + " |"] + [table_line(row) for row in table[1:]]


def write_report(split_name: str, examples: list[dict], results: dict, llm_result, placeholder_result) -> str:
    """Build the Markdown report text."""
    lines = [f"# Evaluation results: {split_name} set", ""]
    lines.append(f"Examples: {len(examples)}")
    groups = Counter(example["group"] for example in examples)
    lines.append("Groups: " + ", ".join(f"{group} {count}" for group, count in sorted(groups.items())))
    lines.append("")

    pii_counts = Counter(label for example in examples for label, _ in example["pii"])
    clue_counts = Counter(attribute for example in examples for attribute, _ in example["clues"])
    lines += ["## Gold label counts", ""]
    lines += markdown_table(["PII type", "Count"], sorted(pii_counts.items()))
    lines += [""]
    lines += markdown_table(["Residual clue type", "Count"], sorted(clue_counts.items()))
    lines += [""]

    lines += ["## Precision / recall / F1 per PII type (exact span match)", "",
              "Each cell is precision / recall / F1.", ""]
    rows = []
    for label in sorted(pii_counts):
        row = [label]
        for result in results.values():
            label_counts = result["counts"][label]
            precision, recall, f1 = precision_recall_f1(
                label_counts["exact"], label_counts["predicted"], label_counts["gold"]
            )
            row.append(f"{precision:.2f} / {recall:.2f} / {f1:.2f}")
        rows.append(row)
    lines += markdown_table(["PII type", *results], rows)

    lines += ["", "## Overall (micro average over all PII types)", ""]
    rows = []
    for name, result in results.items():
        exact = sum(counts["exact"] for counts in result["counts"].values())
        predicted = sum(counts["predicted"] for counts in result["counts"].values())
        gold = sum(counts["gold"] for counts in result["counts"].values())
        precision, recall, f1 = precision_recall_f1(exact, predicted, gold)
        rows.append([name, f"{precision:.2f}", f"{recall:.2f}", f"{f1:.2f}", predicted - exact])
    lines += markdown_table(["Component", "Precision", "Recall", "F1", "Wrong masks"], rows)

    lines += ["", "## Detected vs. completely masked", "",
              "A span can be found but only partly hidden (for example a phone number without its extension).", ""]
    rows = []
    for name, result in results.items():
        checks = result["span_checks"]
        gold = checks["gold"] or 1
        rows.append([name, f"{checks['touched'] / gold:.0%}", f"{checks['fully_masked'] / gold:.0%}",
                     f"{checks['exact'] / gold:.0%}"])
    lines += markdown_table(["Component", "Touched", "Fully masked", "Exact span"], rows)

    lines += ["", "## TextCloak mistakes, one line each", ""]
    for example in examples:
        predicted = detect_pii(example["text"])
        gold_keys = {(span["label"], span["start"], span["end"]) for span in example["gold_spans"]}
        predicted_keys = {(span["label"], span["start"], span["end"]) for span in predicted}
        for label, start, end in sorted(gold_keys - predicted_keys, key=lambda key: key[1]):
            lines.append(f"- {example['id']} missed {label}: `{example['text'][start:end]}`")
        for label, start, end in sorted(predicted_keys - gold_keys, key=lambda key: key[1]):
            lines.append(f"- {example['id']} wrong {label}: `{example['text'][start:end]}`")

    passed, checked = placeholder_result
    lines += ["", "## Existing placeholder safety", "",
              f"{passed} of {checked} texts that already contained a placeholder restored correctly."]

    lines += ["", "## Local LLM residual-clue check (Ollama)", ""]
    if llm_result is None:
        lines.append("Skipped: Ollama was not available.")
    else:
        total = llm_result["total_guesses"]
        useful = llm_result["useful_guesses"]
        lines.append(f"Texts with labeled clues: {llm_result['example_count']}")
        lines.append(f"Guesses returned: {total}, matching a labeled clue: {useful}"
                     f" (precision {useful / total if total else 0:.2f})")
        lines.append("")
        rows = [
            [attribute, counts["gold"], counts["found"], counts["cue_found"]]
            for attribute, counts in sorted(llm_result["attribute_counts"].items())
        ]
        lines += markdown_table(["Clue type", "Labeled", "Found (type + cue)", "Cue flagged under any type"], rows)

    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate PII detection components")
    parser.add_argument("--split", choices=["dev", "test"], default="test")
    parser.add_argument("--skip-llm", action="store_true", help="Do not call local Ollama")
    arguments = parser.parse_args()

    examples = load_examples(f"{arguments.split}_set.jsonl")
    components = {
        "Stock Presidio": make_stock_presidio(),
        "Rules only": lambda text: remove_overlapping_spans(run_rule_detection(text)),
        "NER only (spaCy)": lambda text: remove_overlapping_spans(run_ner_detection(text)),
        "TextCloak (rules + NER)": detect_pii,
    }
    results = {name: score_component(examples, detect) for name, detect in components.items()}
    llm_result = None if arguments.skip_llm else run_llm_check(examples)
    placeholder_result = check_placeholder_safety(examples)

    report = write_report(arguments.split, examples, results, llm_result, placeholder_result)
    output_file = EVALUATION_FOLDER / f"results_{arguments.split}.md"
    output_file.write_text(report, encoding="utf-8")
    print(report)
    print(f"Saved to {output_file}")


if __name__ == "__main__":
    main()
