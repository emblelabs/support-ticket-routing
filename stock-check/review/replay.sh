#!/bin/bash
# Run with bash from review/. Keep the parent lab's private socket and EXIT trap.
set -eu
cd ..
. ./replay.sh
cd "$base/run"
run_odoo shell < "$root/review/review.py" > "$base/review.log" 2>&1
query() { psql -X -v ON_ERROR_STOP=1 -d "$PGDATABASE" --csv -f "$1"; }
query "$root/readback.sql" > unchanged.csv
cmp saved.csv unchanged.csv
query "$root/stock.sql" > stock-after-review.csv
cmp after.csv stock-after-review.csv
query "$root/review/assignments.sql" > assignments.csv
"$PYTHON" -B "$root/review/verify.py" "$base/run"
