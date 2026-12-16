#!/usr/bin/env bash
# One owner group (@acme/billing), two unrelated concerns left uncommitted:
# a refactor of invoice.py and a new discounts feature.
set -euo pipefail
git init -q -b main .
git config user.name "Eval Bot"; git config user.email "eval@example.com"
mkdir -p .github billing tests
echo "/billing/ @acme/billing" > .github/CODEOWNERS
echo "/tests/   @acme/billing" >> .github/CODEOWNERS
cat > billing/invoice.py <<'PY'
def total(items):
    t = 0
    for i in items:
        t = t + i["price"] * i["qty"]
    tax = t * 0.1
    return round(t + tax, 2)
PY
git add -A; git commit -qm "Initial commit"
# Concern 1: refactor (no behaviour change)
cat > billing/invoice.py <<'PY'
TAX_RATE = 0.1


def subtotal(items):
    return sum(item["price"] * item["qty"] for item in items)


def total(items):
    net = subtotal(items)
    return round(net * (1 + TAX_RATE), 2)
PY
# Concern 2: new feature
cat > billing/discounts.py <<'PY'
def apply_coupon(amount, coupon):
    if coupon == "WELCOME10":
        return round(amount * 0.9, 2)
    return amount
PY
cat > tests/test_discounts.py <<'PY'
from billing.discounts import apply_coupon


def test_welcome_coupon():
    assert apply_coupon(100, "WELCOME10") == 90


def test_unknown_coupon():
    assert apply_coupon(100, "NOPE") == 100
PY
