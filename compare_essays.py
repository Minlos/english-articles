"""Compare PERSUADE 2.0 groups within matched assignment and background strata."""

import argparse
import csv
import re
from collections import Counter, defaultdict
from statistics import mean

WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)*")
SENTENCE_BREAK = re.compile(r"[.!?]+(?:\s|$)|\n+")
METRICS = ("I/me/my per 1,000 tokens", "Articles per 1,000 tokens", "Tokens per sentence")
SECTIONS = {"Lead", "Position", "Claim", "Evidence", "Counterclaim", "Rebuttal", "Concluding Statement"}
STRATUM = ("prompt_name", "task", "grade_level", "provider", "ell_status")


def measure(text):
    tokens = WORD.findall(text.lower())
    if not tokens:
        return None
    counts = Counter(tokens)
    sentence_count = sum(bool(WORD.search(part)) for part in SENTENCE_BREAK.split(text))
    return (
        1000 * sum(counts[word] for word in ("i", "me", "my")) / len(tokens),
        1000 * sum(counts[word] for word in ("a", "an", "the")) / len(tokens),
        len(tokens) / sentence_count,
    )


def load_essays(path):
    essays = {}
    sections = defaultdict(list)
    csv.field_size_limit(2**30)
    with open(path, newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        for row in reader:
            essay_id = row["essay_id"]
            gender = row["gender"]
            if not essay_id or gender not in {"F", "M", "Female", "Male"}:
                continue
            if essay_id not in essays:
                essay = measure(row["full_text"])
                if essay is None:
                    continue
                context = tuple(row[key] for key in STRATUM)
                essays[essay_id] = (context, gender[0], essay)
            kind = row["discourse_type"]
            if kind in SECTIONS and row["discourse_text"]:
                section = measure(row["discourse_text"])
                if section is not None:
                    sections[essay_id, kind].append(section)
    return essays, sections


def compare(entries):
    strata = defaultdict(lambda: {"F": [], "M": []})
    for context, gender, values in entries:
        strata[context][gender].append(values)
    matched = [
        (context[0], groups, min(len(groups["F"]), len(groups["M"])))
        for context, groups in strata.items()
        if min(len(groups["F"]), len(groups["M"])) >= 5
    ]
    total_weight = sum(weight for _, _, weight in matched)
    used = sum(len(groups["F"]) + len(groups["M"]) for _, groups, _ in matched)
    print(f"{used:,} essays across {len(matched)} strata with at least five per group")
    if not total_weight:
        return

    for index, label in enumerate(METRICS):
        female_total = male_total = 0
        prompt_totals = defaultdict(float)
        prompt_weights = Counter()
        for prompt, groups, weight in matched:
            female, male = (
                mean(values[index] for values in groups[gender]) for gender in ("F", "M")
            )
            female_total += female * weight
            male_total += male * weight
            prompt_totals[prompt] += (female - male) * weight
            prompt_weights[prompt] += weight

        female = female_total / total_weight
        male = male_total / total_weight
        equal_prompt = mean(gap / prompt_weights[prompt] for prompt, gap in prompt_totals.items())
        positive = sum(gap > 0 for gap in prompt_totals.values())
        negative = sum(gap < 0 for gap in prompt_totals.values())
        print(
            f"{label:29} F {female:6.2f}  M {male:6.2f}  F−M {female - male:+6.2f}"
            f"  equal-prompt gap {equal_prompt:+6.2f}"
            f"  positive prompts {positive}/{len(prompt_totals)}, negative {negative}/{len(prompt_totals)}"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", help="Path to the complete PERSUADE 2.0 training CSV")
    args = parser.parse_args()
    essays, sections = load_essays(args.csv)

    print(f"Eligible essays before alignment: {len(essays):,}")
    print("\nFull essays")
    compare(essays.values())
    for task in sorted({context[1] for context, _, _ in essays.values()}):
        print(f"\nTask: {task}")
        compare(entry for entry in essays.values() if entry[0][1] == task)
    for kind in sorted(SECTIONS):
        print(f"\nSection: {kind}")
        compare(
            (*essays[essay_id][:2], tuple(map(mean, zip(*values))))
            for (essay_id, section), values in sections.items()
            if section == kind
        )


if __name__ == "__main__":
    main()
