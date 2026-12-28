#!/bin/bash
# Run from shift-review. Requires a local Odoo 19 checkout, Python dependencies
# and the PostgreSQL 16 command-line programs on PATH. No download or existing DB.
set -eu
umask 077
: "${ODOO:?Point ODOO to the absolute path of your Odoo 19 Community source checkout}"
: "${PYTHON:?Point PYTHON to the absolute path of a Python with Odoo installed or its dependencies}"
case "$ODOO" in /*) ;; *) exit 2;; esac
case "$PYTHON" in /*) ;; *) exit 2;; esac
for cmd in initdb pg_ctl createdb psql; do command -v "$cmd" >/dev/null; done
for f in "$ODOO/odoo-bin" "$PYTHON" ../warning-recovery/{tasks,views,final}.csv seed.py move.py readback.sql verify.py; do test -f "$f"; done
root="$PWD"
base=$(mktemp -d /tmp/shift-lab.XXXXXXXX)
echo "Disposable lab and output directory $base"
mkdir "$base/socket" "$base/home" "$base/run"
export HOME="$base/home" PGHOST="$base/socket" PGPORT=55497 PGUSER=emble_lab PGDATABASE=emble_shift_seed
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
cp ../warning-recovery/{tasks,views,final}.csv "$base/run/"
cd "$base/run"
run_odoo server -i crm --without-demo=True --stop-after-init > "$base/modules.log" 2>&1
run_odoo shell < "$root/seed.py" > "$base/seed.log" 2>&1
for policy in note deal activity overwrite check; do
    export POLICY="$policy" PGDATABASE="emble_shift_$policy"
    createdb -h "$PGHOST" -T emble_shift_seed "$PGDATABASE"
    run_odoo shell < "$root/move.py" > "$base/$policy.log" 2>&1
    psql -X --csv -v ON_ERROR_STOP=1 -v policy="$policy" -f "$root/readback.sql" > "$base/$policy.csv"
    if test "$policy" = note; then head -n 1 "$base/$policy.csv" > saved.csv; fi
    tail -n +2 "$base/$policy.csv" >> saved.csv
done
cd "$root"
"$PYTHON" -B verify.py "$base/run"
