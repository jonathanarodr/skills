# Adapter: generic

Use when no harness-specific adapter matches. The structural checks (C0-C9) run
normally. Check C10 is skipped because there is no usage data: say so in the
report ("usage not available for this environment") instead of guessing.

To add an adapter for another harness, create `references/adapters/<harness>.md`
describing where skills live and how usage is recorded, plus
`scripts/adapters/<harness>_usage.py` printing the same JSON shape as
`claude_code_usage.py`:

```json
{"window": {"sessions": 50, "from": "ISO date", "to": "ISO date"},
 "skills": [{"name": "x", "uses_total": 3, "uses_in_window": 1, "last_used": "ISO date"}]}
```
