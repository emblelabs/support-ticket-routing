#!/bin/bash
# Run from stock-check. Requires a local Odoo 19 checkout, Python dependencies
# and the PostgreSQL 16 command-line programs on PATH. No download or existing DB.
set -eu
umask 077
: "${ODOO:?Point ODOO to the absolute path of your Odoo 19 Community source checkout}"
: "${PYTHON:?Point PYTHON to the absolute path of a Python with Odoo installed or its dependencies}"
case "$ODOO" in /*) ;; *) exit 2;; esac
case "$PYTHON" in /*) ;; *) exit 2;; esac
for cmd in initdb pg_ctl createdb psql; do command -v "$cmd" >/dev/null; done
for f in "$ODOO/odoo-bin" "$PYTHON" ../branch-check/results.csv experiment.py stock.sql readback.sql verify.py; do test -f "$f"; done
root="$PWD"
base=$(mktemp -d /tmp/branch-lab.XXXXXXXX)
echo "Disposable lab and output directory $base"
mkdir "$base/socket" "$base/home" "$base/run"
export HOME="$base/home" PGHOST="$base/socket" PGPORT=55488 PGUSER=emble_lab PGDATABASE=emble_stock_lab
unset PGSERVICE PGSERVICEFILE PGOPTIONS PGPASSWORD PGHOSTADDR PGPASSFILE ODOO_RC
initdb -D "$base/db" --username=emble_lab --locale=C --encoding=UTF8 --auth-local=trust --auth-host=reject > "$base/init.log"
pg_ctl -D "$base/db" -l "$base/server.log" -o "-c listen_addresses='' -k $PGHOST -p $PGPORT" start
trap 'pg_ctl -D "$base/db" -m fast stop' EXIT
createdb -h "$PGHOST" -T template0 "$PGDATABASE"
run_odoo() {
    local command=$1
    shift
    "$PYTHON" -B "$ODOO/odoo-bin" "$command" -c /dev/null --no-http --max-cron-threads=0 \
      -r "$PGUSER" --db_host="$PGHOST" --db_port="$PGPORT" --addons-path="$ODOO/addons" \
      --data-dir="$base/files" -d "$PGDATABASE" "$@"
}
cp stock.sql ../branch-check/results.csv "$base/run/"
cd "$base/run"
run_odoo server -i stock --without-demo=all --stop-after-init > "$base/modules.log" 2>&1
run_odoo shell < "$root/experiment.py" > "$base/replay.log" 2>&1
psql -X -v ON_ERROR_STOP=1 -d "$PGDATABASE" --csv -f "$root/readback.sql" > saved.csv
psql -X -v ON_ERROR_STOP=1 -d "$PGDATABASE" --csv -f "$root/stock.sql" > after.csv
cd "$root"
"$PYTHON" -B verify.py "$base/run"
