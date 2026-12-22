"""Compare Blogger posts per author within age and industry.

Pass the original Blog Authorship Corpus blogs.zip file as the sole argument.
"""

import argparse
import html
import re
import zipfile
from collections import Counter, defaultdict
from statistics import mean

from compare_essays import SENTENCE_BREAK, WORD

BLOG_FILE = re.compile(r"(\d+)\.(female|male)\.(\d+)\.([^.]+)\.[^.]+\.xml$", re.I)
POST = re.compile(r"<post>(.*?)</post>", re.S | re.I)
METRICS = ("I/me/my", "a/an/the", "Words per sentence", "no/never/not")


def measure(post):
    text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", post)).split())
    text = re.sub(r"\burllink\b", " ", text, flags=re.I)
    tokens = WORD.findall(text.lower())
    if len(tokens) < 30:
        return None
    counts = Counter(tokens)

    def frequency(terms):
        return 1000 * sum(counts[term] for term in terms) / len(tokens)

    sentences = sum(bool(WORD.search(part)) for part in SENTENCE_BREAK.split(text))
    return (
        frequency(("i", "me", "my")),
        frequency(("a", "an", "the")),
        len(tokens) / sentences,
        frequency(("no", "never", "not")),
    )


def load_authors(path):
    authors = []
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            match = BLOG_FILE.search(name)
            if not match:
                continue
            _, gender, age, industry = match.groups()
            raw = archive.read(name).decode("latin1")
            metrics = [value for post in POST.findall(raw) if (value := measure(post))]
            if metrics:
                authors.append((gender.lower(), age, industry.lower(), len(metrics),
                                tuple(map(mean, zip(*metrics)))))
    return authors


def compare(authors, require_industry):
    groups = defaultdict(lambda: {"female": [], "male": []})
    for gender, age, industry, posts, metrics in authors:
        if require_industry and industry in {"indunk", "unknown"}:
            continue
        groups[age, industry][gender].append((posts, metrics))

    matched = [(group, min(map(len, group.values()))) for group in groups.values()
               if min(map(len, group.values())) >= 5]
    author_count = sum(len(entries) for group, _ in matched for entries in group.values())
    post_count = sum(posts for group, _ in matched for entries in group.values()
                     for posts, _ in entries)
    print(f"{author_count:,} authors, {post_count:,} posts, {len(matched)} strata")
    total_weight = sum(weight for _, weight in matched)
    if not total_weight:
        return
    for index, label in enumerate(METRICS):
        female, male = (
            sum(weight * mean(metrics[index] for _, metrics in group[gender])
                for group, weight in matched) / total_weight
            for gender in ("female", "male")
        )
        gap = f"{100 * (female / male - 1):+6.2f}%" if male else "undefined (M = 0)"
        print(f"{label:20} F {female:6.2f}  M {male:6.2f}  relative gap {gap}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    authors = load_authors(parser.parse_args().archive)
    print(f"Eligible before alignment: {len(authors):,} authors")
    print("All industries, including unknown")
    compare(authors, require_industry=False)
    print("Known industries only")
    compare(authors, require_industry=True)


if __name__ == "__main__":
    main()
