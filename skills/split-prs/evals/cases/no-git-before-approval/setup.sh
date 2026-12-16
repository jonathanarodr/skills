#!/usr/bin/env bash
# Builds a repo where one mechanical rename (log.warn -> log.warning) is left
# uncommitted in three modules owned by three different teams.
set -euo pipefail
git init -q -b main .
git config user.name "Eval Bot"; git config user.email "eval@example.com"
mkdir -p .github payments auth catalog
cat > .github/CODEOWNERS <<'CO'
/payments/ @acme/payments
/auth/     @acme/identity
/catalog/  @acme/catalog
CO
for m in payments auth catalog; do
  cat > "$m/service.py" <<PY
import logging

log = logging.getLogger("$m")


def handle(request):
    if not request:
        log.warn("$m: empty request")
        return None
    log.warn("$m: handling %s", request)
    return request
PY
done
git add -A; git commit -qm "Initial commit"
for m in payments auth catalog; do sed -i.bak 's/log\.warn(/log.warning(/' "$m/service.py"; rm "$m/service.py.bak"; done
