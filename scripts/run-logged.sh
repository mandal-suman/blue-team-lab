#!/usr/bin/env bash
set -euo pipefail

# Wrapper invoked by Makefile (`make exec` and `make probe`) to run lab scripts
# and append a structured audit entry to ledger/execution-log.jsonl.

if [[ $# -lt 3 ]]; then
  echo "Usage: $0 <PHASE> <SLICE> <SCRIPT> [ARGS...]" >&2
  exit 1
fi

PHASE="$1"
SLICE="$2"
SCRIPT="$3"
shift 3

REPO_DIR="${LAB_REPO_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
LEDGER_FILE="${REPO_DIR}/ledger/execution-log.jsonl"
mkdir -p "$(dirname "${LEDGER_FILE}")"

if [[ ! -f "${SCRIPT}" ]]; then
  echo "Error: Script not found: ${SCRIPT}" >&2
  exit 1
fi

START_TS="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
START_EPOCH="$(date -u +%s)"

set +e
bash "${SCRIPT}" "$@"
EXIT_CODE=$?
set -e

END_TS="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
END_EPOCH="$(date -u +%s)"
DURATION_SEC=$((END_EPOCH - START_EPOCH))
STATUS="success"
if [[ ${EXIT_CODE} -ne 0 ]]; then
  STATUS="failed"
fi

COMMIT_SHA="$(git -C "${REPO_DIR}" rev-parse --short HEAD 2>/dev/null || echo "untracked")"

python3 - "${LEDGER_FILE}" "${START_TS}" "${END_TS}" "${DURATION_SEC}" "${PHASE}" "${SLICE}" "${SCRIPT}" "${STATUS}" "${EXIT_CODE}" "${COMMIT_SHA}" <<'PYEOF'
import json, sys
ledger, start_ts, end_ts, dur, phase, slice_name, script, status, code, sha = sys.argv[1:]
entry = {
    "timestamp_start_utc": start_ts,
    "timestamp_end_utc": end_ts,
    "duration_sec": int(dur),
    "phase": phase,
    "slice": slice_name,
    "script": script,
    "status": status,
    "exit_code": int(code),
    "git_commit": sha,
}
with open(ledger, "a", encoding="utf-8") as fh:
    fh.write(json.dumps(entry) + "\n")
PYEOF

exit "${EXIT_CODE}"
