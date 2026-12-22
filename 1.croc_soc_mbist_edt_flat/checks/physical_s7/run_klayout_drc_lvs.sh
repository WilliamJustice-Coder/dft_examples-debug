#!/usr/bin/env bash
# ==============================================================================
# Croc SoC Example 1 (IHP SG13G2 130nm) 閳?Foundry KLayout DRC & LVS Signoff Runner
#
# PURPOSE:
#   Ready-to-run batch signoff script for an external workstation/container that
#   has KLayout (>= 0.28) installed. The current EDA VM does NOT have
#   calibre, klayout, magic, netgen, icv, or pegasus binaries installed, so full
#   foundry tape-out DRC/LVS has NOT been executed yet and MUST NOT be claimed.
#
# INPUTS (S7 v5 verified baseline):
#   - Merged GDSII : croc_chip.gds  (SHA-256: 75506d38468c98c0bda3cdd1c9e4443af5901c87966384b789ed8d9dad91137b)
#   - Gate Netlist : routed.clean.vg (SHA-256: d8baace8b9ce46f7b4002c097a8ed3b58e69f178a72a5505ac0a166d47b8363e)
#   - Official IHP SG13G2 KLayout decks under $PDK/libs.tech/klayout/tech/{drc,lvs}
# ==============================================================================
set -euo pipefail

PDK="${PDK:-${PDK_ROOT}}"
S7_DIR="${S7_DIR:-${S7_DIR}}"
OUT_DIR="${OUT_DIR:-$PWD/klayout_signoff_out}"
TOPCELL="${TOPCELL:-croc_chip}"
THREADS="${THREADS:-4}"

GDS="$S7_DIR/croc_chip.gds"
NETLIST="$S7_DIR/routed.clean.vg"
DRC_RUNNER="$PDK/libs.tech/klayout/tech/drc/run_drc.py"
LVS_RUNNER="$PDK/libs.tech/klayout/tech/lvs/run_lvs.py"

# Fail-fast environment & input checks
command -v klayout >/dev/null 2>&1 || { echo "ERROR: klayout binary not found in PATH. Install KLayout >= 0.28 or run inside an IHP/IIC-OSIC container." >&2; exit 2; }
[[ -f "$GDS" ]]        || { echo "ERROR: Missing GDS file: $GDS" >&2; exit 3; }
[[ -f "$NETLIST" ]]    || { echo "ERROR: Missing netlist file: $NETLIST" >&2; exit 3; }
[[ -f "$DRC_RUNNER" ]] || { echo "ERROR: Missing IHP DRC runner: $DRC_RUNNER" >&2; exit 3; }
[[ -f "$LVS_RUNNER" ]] || { echo "ERROR: Missing IHP LVS runner: $LVS_RUNNER" >&2; exit 3; }

mkdir -p "$OUT_DIR/drc" "$OUT_DIR/lvs"
echo "=== KLayout version ==="
klayout -v
echo "=== Input SHA-256 ==="
sha256sum "$GDS" "$NETLIST" | tee "$OUT_DIR/input_sha256.txt"

echo "=== 1. Running IHP SG13G2 Full Foundry DRC (Maximal) ==="
python3 "$DRC_RUNNER" \
  --path="$GDS" \
  --topcell="$TOPCELL" \
  --run_dir="$OUT_DIR/drc" \
  --mp="$THREADS" \
  --run_mode=deep \
  2>&1 | tee "$OUT_DIR/drc/drc_run.log"

echo "=== 2. Running IHP SG13G2 Foundry LVS ==="
# Note: Full transistor-level LVS requires SPICE/CDL subcircuits for stdcell/io/sram
# ($PDK/libs.ref/sg13g2_stdcell/cdl/, sg13g2_io/cdl/, sg13g2_sram/cdl/) merged with
# the gate-level Verilog netlist. Pass --netlist pointing to the converted SPICE netlist
# or let run_lvs.py convert routed.clean.vg if supported by your IHP PDK version.
python3 "$LVS_RUNNER" \
  --layout="$GDS" \
  --netlist="$NETLIST" \
  --topcell="$TOPCELL" \
  --run_dir="$OUT_DIR/lvs" \
  --run_mode=deep \
  2>&1 | tee "$OUT_DIR/lvs/lvs_run.log"

echo "=== Signoff Complete. Inspect $OUT_DIR/drc and $OUT_DIR/lvs ==="
