#!/usr/bin/env bash
#
# run_benchmark.sh — Prepare databases then run the full performance benchmark.
#
# Usage:
#   ./benchmark/privacy_testsuite/run_benchmark.sh <policy> <enfguard_exe>
#
# Example:
#   ./benchmark/privacy_testsuite/run_benchmark.sh gdpr ~/WhyEnf/whymon/bin/lifeboat.exe
#
set -euo pipefail
cd "$(dirname "$0")/../.."   # → miniTwitter_gdpr/

POLICY="${1:?Usage: $0 <policy> <enfguard_exe>}"
EXE="${2:?Usage: $0 <policy> <enfguard_exe>}"
OUTPUT_DIR="output"

echo "══════════════════════════════════════════════════════════"
echo "  Step 1 – Preparing database snapshots"
echo "══════════════════════════════════════════════════════════"
python3 benchmark/privacy_testsuite/prepare_databases.py

echo ""
echo "══════════════════════════════════════════════════════════"
echo "  Step 2 – Running benchmark  (policy=${POLICY})"
echo "══════════════════════════════════════════════════════════"
python3 benchmark/privacy_testsuite/privacy_test.py minitwitter \
    -f "${OUTPUT_DIR}" \
    -p "${POLICY}" \
    -e "${EXE}"

echo ""
echo "══════════════════════════════════════════════════════════"
echo "  Done — results in ${OUTPUT_DIR}/"
echo "══════════════════════════════════════════════════════════"
