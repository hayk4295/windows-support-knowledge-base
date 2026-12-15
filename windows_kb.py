#!/usr/bin/env python3
"""Search an offline Windows 11 support knowledge base."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
import unicodedata

DEFAULT = Path(__file__).with_name("articles.json")
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
WORD = re.compile(r"[^\W_]+")
STOP = {"a", "an", "and", "are", "for", "how", "i", "in", "is", "it", "my",
        "of", "on", "the", "to", "with", "windows", "11"}


def words(s):
    return set(WORD.findall(unicodedata.normalize("NFKC", s).casefold())) - STOP


def nonempty(value):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 4000


def load_articles(path):
    with path.open("rb") as stream:
        raw = stream.read(512 * 1024 + 1)
    if len(raw) > 512 * 1024:
        raise ValueError("article catalog exceeds 512 KiB")
    records = json.loads(raw)
    if not isinstance(records, list) or not 1 <= len(records) <= 200:
        raise ValueError("article catalog must contain 1–200 articles")
    ids = set()
    for article in records:
        if not isinstance(article, dict):
            raise ValueError("expected article object")
        key = article.get("id")
        if not isinstance(key, str) or len(key) > 100 or not ID.fullmatch(key):
            raise ValueError("invalid article ID")
        if key in ids:
            raise ValueError(f"duplicate article ID: {key}")
        ids.add(key)
        for field in ("title", "area", "summary", "escalate"):
            if not nonempty(article.get(field)):
                raise ValueError(f"{key}: invalid {field}")
        for field in ("tags", "steps", "references"):
            items = article.get(field)
            if not isinstance(items, list) or len(items) > 40 or not all(map(nonempty, items)):
                raise ValueError(f"{key}: invalid {field}")
        if not article["steps"]:
            raise ValueError(f"{key}: needs at least one step")
    return records


def search(articles, query, limit):
    terms = words(query)
    if not terms:
        return []
    out = []
    for article in articles:
        counts = Counter()
        for weight, source in [(5, article["title"]), (4, " ".join(article["tags"])),
                               (3, article["area"]), (2, article["summary"]),
                               (1, " ".join(article["steps"]))]:
            for term in terms & words(source):
                counts[term] += weight
        if counts:
            out.append((len(counts), sum(counts.values()), article["id"], article))
    return [a for _, _, _, a in sorted(out, key=lambda x: (-x[0], -x[1], x[2]))[:limit]]


def print_article(article):
    print(f"{article['title']} [{article['id']}]")
    print(f"Area: {article['area']}\n\n{article['summary']}\n\nSteps:")
    for i, step in enumerate(article["steps"], 1):
        print(f"{i}. {step}")
    print(f"\nEscalate when: {article['escalate']}")
    if article["references"]:
        print("\nReferences:")
        for ref in article["references"]:
            print(f"  {ref}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=DEFAULT)
    sub = parser.add_subparsers(dest="command", required=True)
    listing = sub.add_parser("list", help="list articles")
    listing.add_argument("--area", help="exact area name, case-insensitive")
    query = sub.add_parser("search", help="search titles, tags and troubleshooting text")
    query.add_argument("query")
    query.add_argument("--limit", type=int, default=5)
    show = sub.add_parser("show", help="read one article by its ID")
    show.add_argument("article_id")
    for p in (listing, query, show):
        p.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "search" and not 1 <= args.limit <= 50:
        parser.error("search limit must be between 1 and 50")
    try:
        articles = load_articles(args.catalog)
    except (ValueError, OSError, RecursionError) as exc:
        print(f"Cannot load catalog: {exc}", file=sys.stderr)
        return 2

    if args.command == "show":
        article = next((a for a in articles if a["id"] == args.article_id), None)
        if article is None:
            print("No article with that ID.", file=sys.stderr)
            return 1
        if args.json:
            print(json.dumps(article, indent=2))
        else:
            print_article(article)
        return 0

    if args.command == "search":
        found = search(articles, args.query, args.limit)
    else:
        found = sorted((a for a in articles if not args.area or a["area"].casefold() == args.area.casefold()),
                       key=lambda a: a["id"])
    view = [{k: a[k] for k in ("id", "title", "area", "summary")} for a in found]
    if args.json:
        print(json.dumps(view, indent=2))
    elif view:
        for a in view:
            print(f"{a['id']}: {a['title']} ({a['area']})")
            print(f"  {a['summary']}")
    else:
        print("No matching articles.")
    return 0 if view else 1


if __name__ == "__main__":
    sys.exit(main())
