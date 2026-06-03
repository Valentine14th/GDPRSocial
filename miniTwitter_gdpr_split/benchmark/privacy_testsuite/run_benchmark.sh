#!/usr/bin/env bash
#
# run_benchmark.sh — Prepare databases then run the full performance benchmark.
#
# Usage:
#   ./benchmark/privacy_testsuite/run_benchmark.sh <policy> [<enfguard_exe>]
#
# <policy>        e.g. gdpr, minitwit_gdpr, or "split" / "split:<dir>" for
#                 parallel enforcement.
# <enfguard_exe>  path to the enforcer binary. Defaults to ~/Git/whyenf/enfguard
#                 (the same default used by the driver and snapshot builder).
#
# Example:
#   ./benchmark/privacy_testsuite/run_benchmark.sh split ~/Git/whyenf/enfguard
#
set -euo pipefail
cd "$(dirname "$0")/../.."   # → miniTwitter_gdpr/

POLICY="${1:?Usage: $0 <policy> [<enfguard_exe>]}"
EXE="${2:-$HOME/Git/whyenf/enfguard}"
OUTPUT_DIR="output"

# Resolve a relative exe against PATH, then make sure it actually exists and is
# executable — otherwise the Django server crashes on start_threads() with an
# opaque "Django server is not running!" from the driver.
if [[ "${EXE}" != */* ]]; then
    EXE="$(command -v "${EXE}" || echo "${EXE}")"
fi
if [[ ! -x "${EXE}" ]]; then
    echo "Error: enforcer binary not found or not executable: ${EXE}" >&2
    echo "       Pass a valid path as the second argument, e.g.:" >&2
    echo "       $0 ${POLICY} ~/Git/whyenf/enfguard" >&2
    exit 1
fi
echo "Using enforcer binary: ${EXE}"

echo "══════════════════════════════════════════════════════════"
echo "  Step 1 – Preparing database snapshots"
echo "══════════════════════════════════════════════════════════"
.venv/bin/python benchmark/privacy_testsuite/prepare_databases.py --policy "${POLICY}" --exe "${EXE}"

echo ""
echo "══════════════════════════════════════════════════════════"
echo "  Step 2 – Running benchmark  (policy=${POLICY})"
echo "══════════════════════════════════════════════════════════"
.venv/bin/python benchmark/privacy_testsuite/privacy_test.py minitwitter \
    -f "${OUTPUT_DIR}" \
    -p "${POLICY}" \
    -e "${EXE}"

echo ""
echo "══════════════════════════════════════════════════════════"
echo "  Done — results in ${OUTPUT_DIR}/"
echo "══════════════════════════════════════════════════════════"
