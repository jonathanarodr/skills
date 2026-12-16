#!/usr/bin/env bash
# One owner group (@acme/search), one tightly coupled feature that is large
# (a new ranking pipeline spread over several files, ~500 lines).
set -euo pipefail
git init -q -b main .
git config user.name "Eval Bot"; git config user.email "eval@example.com"
mkdir -p .github search
echo "/search/ @acme/search" > .github/CODEOWNERS
cat > search/api.py <<'PY'
def search(index, query):
    return [doc for doc in index if query in doc["text"]]
PY
git add -A; git commit -qm "Initial commit"
mkdir -p search/ranking
cat > search/api.py <<'PY'
from search.ranking.pipeline import rank


def search(index, query):
    hits = [doc for doc in index if query in doc["text"]]
    return rank(hits, query)
PY
cat > search/ranking/pipeline.py <<'PY'
from search.ranking.features import extract
from search.ranking.weights import WEIGHTS


def rank(hits, query):
    scored = [(sum(WEIGHTS[k] * v for k, v in extract(h, query).items()), h) for h in hits]
    return [h for _, h in sorted(scored, key=lambda p: p[0], reverse=True)]
PY
{
  echo "def extract(doc, query):"
  echo "    text = doc['text']"
  echo "    return {"
  for i in $(seq 1 120); do echo "        'f$i': text.count(query) * $i % 7,"; done
  echo "    }"
} > search/ranking/features.py
{
  echo "WEIGHTS = {"
  for i in $(seq 1 120); do echo "    'f$i': 0.$((i % 9 + 1)),"; done
  echo "}"
} > search/ranking/weights.py
{
  echo "from search.ranking.pipeline import rank"
  echo
  for i in $(seq 1 40); do
    printf 'def test_rank_%s():\n    docs = [{"text": "a"}, {"text": "a a"}]\n    assert len(rank(docs, "a")) == 2\n\n\n' "$i"
  done
} > search/ranking/test_pipeline.py
touch search/__init__.py search/ranking/__init__.py
