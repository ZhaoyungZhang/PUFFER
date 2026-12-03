#!/usr/bin/env bash
set -euo pipefail

cd /workspace/PUFFER

HOST="${HOST:-mysql}"
PORT="${PORT:-3306}"
USERNAME="${USERNAME:-root}"
PASSWORD="${PASSWORD:-${PUFFER_MYSQL_PASSWORD:-sqlancer}}"
export PUFFER_MYSQL_PASSWORD="${PUFFER_MYSQL_PASSWORD:-$PASSWORD}"

STAGE1_OUT="/workspace/PUFFER/evaluation/docker_quickstart/stage1"
STAGE2_OUT="/workspace/PUFFER/evaluation/docker_quickstart/stage2"
DOCKER_TOML="/tmp/puffer-docker-investigator.toml"

rm -rf "$STAGE1_OUT" "$STAGE2_OUT"
mkdir -p "$STAGE1_OUT" "$STAGE2_OUT"
trap 'chmod -R a+rX /workspace/PUFFER/evaluation/docker_quickstart 2>/dev/null || true' EXIT

echo "=== [1/3] Running short PUFFER Stage I campaign against ${HOST}:${PORT} ==="
REPORT_ROOT="$STAGE1_OUT" \
HOST="$HOST" \
PORT="$PORT" \
USERNAME="$USERNAME" \
PASSWORD="$PASSWORD" \
MYSQL_EXPECTED_VERSION_PREFIX="${MYSQL_EXPECTED_VERSION_PREFIX:-}" \
DURATION_SECONDS="${DURATION_SECONDS:-25}" \
MAX_CAMPAIGN_DURATION_SECONDS="${MAX_CAMPAIGN_DURATION_SECONDS:-25}" \
WORKERS="${WORKERS:-2}" \
PERF_QUERY_REWRITE_PROVIDER="${PERF_QUERY_REWRITE_PROVIDER:-wetune-static}" \
./scripts/run_mysql_9_7_1_sqlancer.sh campaign

STAGE1_CASES_DIR="$STAGE1_OUT"
if ! find "$STAGE1_OUT" -mindepth 2 -maxdepth 3 -name "metrics.json" -print -quit | grep -q .; then
  echo "No Stage I candidate emitted within ${DURATION_SECONDS:-25}s window; falling back to bundled quickstart cases for live Stage II validation."
  STAGE1_CASES_DIR="/workspace/PUFFER/examples/stage2_quickstart/cases"
fi

cat > "$DOCKER_TOML" <<EOF
[paths]
output_root = "evaluation/docker_quickstart/stage2/investigator"
local_index_path = "evaluation/docker_quickstart/stage2/case_index.sqlite3"
case_roots = ["evaluation", "examples", "experiments_data"]

[limits]
max_rows_per_table = 300000
max_amplification_trials = 12
max_total_minutes = 60
statement_timeout_seconds = 30
max_result_rows = 5000000
max_result_bytes = 2147483648

[[profile]]
name = "mysql-local"
host = "${HOST}"
port = ${PORT}
user = "${USERNAME}"
password_env = "PUFFER_MYSQL_PASSWORD"
expected_version_prefix = "${MYSQL_EXPECTED_VERSION_PREFIX:-}"
EOF

echo "=== [2/3] Running PUFFER Stage II L1 & L2 ==="
python3 scripts/pdg_validation/01_deduplicate.py \
  --input-root "$STAGE1_CASES_DIR" \
  --dbms mysql \
  --output-dir "$STAGE2_OUT/l1"

python3 scripts/pdg_validation/02_cluster.py \
  --input-ir "$STAGE2_OUT/l1/case_deltas.jsonl" \
  --dbms mysql \
  --output-dir "$STAGE2_OUT/l2" \
  --threshold 0.70

echo "=== [3/3] Running PUFFER Stage II L3 live 1x/10x scale-up validation ==="
python3 scripts/pdg_validation/03_scale_validate.py \
  --representatives "$STAGE2_OUT/l2/family_representatives.tsv" \
  --dbms mysql \
  --output-dir "$STAGE2_OUT/l3" \
  --config "$DOCKER_TOML" \
  --profile mysql-local \
  --scale 10 \
  --warmups 1 \
  --rounds 3 \
  --query-timeout-s 20 \
  --min-speedup 3.0 \
  --amplification-gap-multiplier 2.0 \
  --scaled-min-gap-ms 5.0

echo "=== Docker quickstart complete! Outputs saved under evaluation/docker_quickstart/ ==="
