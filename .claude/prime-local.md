# travel-harness: local inventory (for `/b1prime` and `/light-prime`)

Read-only: this never changes a file, commits or republishes. To rebuild and republish, use `/tr-status`.
Report the output under the heading **TRAVEL INVENTORY**.

```bash
REPO_ROOT=$(git rev-parse --show-toplevel 2>/dev/null || echo "$PWD")
cd "$REPO_ROOT" 2>/dev/null || true
echo "=== TRAVEL INVENTORY ==="
python3 scripts/build_dashboard.py --check 2>&1 | tail -5
python3 - <<'PY'
import pathlib, yaml
for f in sorted(pathlib.Path("trips").glob("*/trip.yaml")):
    t = yaml.safe_load(f.read_text())
    todo = [b["id"] for b in t.get("bookings", []) if b.get("status") in ("to_book", "to_confirm")]
    print(f"{t['id']}: {t.get('status')} {t.get('start')} to {t.get('end')}; to book: {', '.join(todo) or 'nothing'}")
    for o in t.get("open", []) or []:
        print(f"  open ({o.get('waiting_on')}){' URGENT' if o.get('urgent') else ''}: {o['ask']}")
PY
true
```

Do not print booking references, addresses or phone numbers.
