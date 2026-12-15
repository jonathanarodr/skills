#!/usr/bin/env python3
"""Flag skill pairs whose descriptions overlap enough to misfire (check C8).

Usage: find_overlap.py <dir> [--threshold 0.35] [--json] [--include-fixtures]

Score is Jaccard similarity over content words (stopwords removed, light
stemming). A high score is a hint to review, not a verdict.
"""

import argparse
import itertools
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import find_skills, parse_frontmatter, read_inside, skill_md_path, emit, safe  # noqa: E402

STOP = set("""
a an and are as at be by can do does for from has have how i if in into is it its
of on or our so than that the their them then there these this those to use used
uses using via was we when whenever where which while who will with without you
your user users skill skills asks ask asked such like also any all each more most
not other should would could e g eg ie etc one two
""".split())


def words(text):
    out = set()
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if len(w) < 3 or w in STOP:
            continue
        for suf in ("ing", "ions", "ion", "es", "s", "ed"):
            if len(w) > 5 and w.endswith(suf):
                w = w[: -len(suf)]
                break
        out.add(w)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("target")
    ap.add_argument("--threshold", type=float, default=0.35)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--include-fixtures", action="store_true")
    args = ap.parse_args(argv)

    descs = {}
    for s in find_skills(args.target, args.include_fixtures):
        raw = read_inside(s, skill_md_path(s))
        if raw is None:
            continue  # SKILL.md is a symlink leaving the folder: not read
        fm = parse_frontmatter(raw)
        d = fm.fields.get("description")
        if isinstance(d, str) and d:
            descs[os.path.basename(s)] = words(d)

    pairs = []
    for (a, wa), (b, wb) in itertools.combinations(sorted(descs.items()), 2):
        if not wa or not wb:
            continue
        score = len(wa & wb) / len(wa | wb)
        if score >= args.threshold:
            pairs.append({"a": a, "b": b, "score": round(score, 3),
                          "shared": sorted(wa & wb)[:15]})
    pairs.sort(key=lambda p: -p["score"])
    payload = {"threshold": args.threshold, "skills_compared": len(descs), "pairs": pairs}

    def text(p):
        if not p["pairs"]:
            print("no overlapping pairs at threshold %.2f (%d skills)" % (p["threshold"], p["skills_compared"]))
        for pr in p["pairs"]:
            print("%.2f  %s <-> %s  shared: %s" % (pr["score"], safe(pr["a"]), safe(pr["b"]),
                                                  safe(", ".join(pr["shared"]))))

    emit(payload, args.json, text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
