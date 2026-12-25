#!/usr/bin/env bash
# ==============================================================================
# Croc SoC Example 1 (IHP SG13G2 130nm) - Foundry KLayout DRC & Antenna Runner
#
# VERIFIED BASELINE (KLayout 0.30.14 on croc_chip_v7.gds):
#   - croc_chip_v7.gds SHA-256 : c3954ba8b9adb2198a124cda5fcbc6e77fced3ca2ee504b14641638ac5e28fba
#   - --precheck_drc --no_density --disable_extra_rules : 0 violations (PASS)
#   - --antenna_only                                    : 0 violations (PASS)
#   - Note: Transistor-level LVS (run_lvs.py), Dummy Metal Density Fill, and
#     Sealring generation remain separate pre-MPW steps.
# ==============================================================================
set -euo pipefail

PDK="${PDK:-${PDK_ROOT}}"
S7_DIR="${S7_DIR:-$PWD}"
OUT_DIR="${OUT_DIR:-$PWD/klayout_signoff_out}"
TOPCELL="${TOPCELL:-croc_chip}"
THREADS="${THREADS:-4}"

GDS="${GDS:-$S7_DIR/croc_chip_v7.gds}"
DRC_RUNNER="$PDK/libs.tech/klayout/tech/drc/run_drc.py"

command -v klayout >/dev/null 2>&1 || { echo "ERROR: klayout binary not found in PATH (requires KLayout >= 0.28)." >&2; exit 2; }
[[ -f "$GDS" ]]        || { echo "ERROR: Missing GDS file: $GDS" >&2; exit 3; }
[[ -f "$DRC_RUNNER" ]] || { echo "ERROR: Missing IHP DRC runner: $DRC_RUNNER" >&2; exit 3; }

mkdir -p "$OUT_DIR/precheck" "$OUT_DIR/antenna"
echo "=== KLayout version ==="
klayout -v
echo "=== Input SHA-256 ==="
sha256sum "$GDS" | tee "$OUT_DIR/input_sha256.txt"

echo "=== 1. Running IHP SG13G2 Official Precheck DRC (FEOL + BEOL + Offgrid) ==="
python3 "$DRC_RUNNER" \
  --path="$GDS" \
  --topcell="$TOPCELL" \
  --run_dir="$OUT_DIR/precheck" \
  --mp="$THREADS" \
  --precheck_drc \
  --no_density \
  --disable_extra_rules \
  --run_mode=deep \
  2>&1 | tee "$OUT_DIR/precheck/run_precheck.log"

echo "=== 2. Running IHP SG13G2 Full-Chip Antenna Check (M1-TM2 & Via1-TV2) ==="
python3 "$DRC_RUNNER" \
  --path="$GDS" \
  --topcell="$TOPCELL" \
  --run_dir="$OUT_DIR/antenna" \
  --mp="$THREADS" \
  --antenna_only \
  --run_mode=deep \
  2>&1 | tee "$OUT_DIR/antenna/run_antenna.log"

echo "=== DRC & Antenna Signoff Complete. Inspect $OUT_DIR/precheck and $OUT_DIR/antenna ==="
