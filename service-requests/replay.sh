#!/bin/bash
# Run here with a full Odoo Community 19 checkout, its Python environment and
# the PostgreSQL 16 utilities on PATH. No existing database or network service.
set -eu
umask 077
: "${ODOO:?Set ODOO to the absolute path of the Odoo checkout}"
: "${PYTHON:?Set PYTHON to an absolute interpreter path}"
case "$ODOO" in /*) ;; *) exit 2;; esac
case "$PYTHON" in /*) ;; *) exit 2;; esac
for c in initdb pg_ctl createdb psql; do command -v "$c" >/dev/null; done
for f in "$ODOO/odoo-bin" "$ODOO/addons/project/models/project_task.py" "$PYTHON" inputs.csv reviews.csv run.py readback.sql verify.py; do test -f "$f"; done
root="$PWD"
base=$(mktemp -d /tmp/service-lab.XXXXXXXX)
echo "Disposable lab and output directory $base/run"
mkdir "$base/socket" "$base/home" "$base/run"
export HOME="$base/home" PGHOST="$base/socket" PGPORT=55486 PGUSER=emble_lab PGDATABASE=emble_service_seed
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
cp inputs.csv reviews.csv "$base/run/"
cd "$base/run"
run_odoo server -i project --without-demo=True --stop-after-init > "$base/modules.log" 2>&1
for policy in distance review; do
    export POLICY="$policy" PGDATABASE="emble_service_$policy"
    createdb -h "$PGHOST" -T emble_service_seed "$PGDATABASE"
    for stage in before closed later; do
        export PHASE="$stage"
        run_odoo shell < "$root/run.py" > "$base/$policy-$stage.log" 2>&1
        psql -X --csv -v ON_ERROR_STOP=1 -v policy="$policy" -v stage="$stage" \
            -f "$root/readback.sql" > "$base/$policy-$stage.csv"
        if ! test -f saved.csv; then head -n 1 "$base/$policy-$stage.csv" > saved.csv; fi
        tail -n +2 "$base/$policy-$stage.csv" >> saved.csv
    done
done
cmp saved.csv "$base/orm.csv"
"$PYTHON" -B "$root/verify.py" "$base/run"
echo "Odoo user and SQL snapshots match. Results are in $base/run"
