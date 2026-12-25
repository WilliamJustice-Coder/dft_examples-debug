# Croc SoC Example 1 (IHP SG13G2 130 nm) — KLayout 0.30.14 DRC Root-Cause Closure Report (v7)

- **Tooling**: KLayout `0.30.14`, Synopsys IC Compiler II `X-2025.06-SP1`, official `ihp-sg13g2` foundry DRC rule decks
- **Final Layout Artifact**: `$WORK_ROOT/s7_signoff/icc2_s7/croc_chip_v7.gds`
  - **Size**: `124,436,480` bytes (118.7 MB), DBU `0.001 um` (1 nm)
  - **SHA-256**: `c3954ba8b9adb2198a124cda5fcbc6e77fced3ca2ee504b14641638ac5e28fba`
  - **Source ICC2 Block**: `croc_s7_v3.nlib:croc_s7_v6_filled` (derived cleanly from frozen `croc_s7_v5_final`)

## 1. Quantitative DRC Closure Progression

| Stage / Check Suite | Total Violations | Key Engineering Details |
|---|---:|---|
| Initial S7 v5 GDS (`croc_chip.gds`) full geometric DRC (`--no_density --disable_extra_rules`) | **698,635** | Triggered by `GDS-017` layer-map syntax rejection (`CntB.h1` 279,726, `M1.b` 164,048, `Gat.b` 118,926, `Sdiod.e/d` 32,282/32,208, `Pas.b` 9,191, `forbidden.*`) |
| **Fix 1** (`croc_chip_v6.gds`: native ICC2 layer map `sg13g2_icc2_native.map` + `-layer_map_format icc2 -units 1000`) | **9,284** | **-98.7%** reduction; **ALL 7 metal layers + 6 via layers (BEOL) + GatPoly/Passiv/Forbidden/Offgrid = 0 violations**; remaining 5 FEOL items led by `NW.b` (3,917) |
| **Fix 2** (`croc_chip_v7.gds`: inserted **209,654** `sg13g2_fill_8/4/2/1` fillers with explicit `VDD`/`VSS` PG connection) | `nwell`: **0**<br>`metal1`: **0**<br>`metaln`: **0** | `NW.b` reduced from **3,917 -> 0**; ICC2 `check_routes`, `check_lvs`, `check_pg_connectivity`, and `check_pg_drc` all **0 errors** |
| **Official IHP Foundry Precheck DRC** (`--precheck_drc --no_density --disable_extra_rules`, FEOL + BEOL + Offgrid) | **0 (PASS)** | `croc_chip_v7_croc_chip_full.lyrdb`: `total=0` (runtime 927.48 s) |
| **Official IHP Full-Chip Antenna DRC** (`--antenna_only`, M1–TM2 & Via1–TV2 single/cumulative ratios) | **0 (PASS)** | `croc_chip_v7_croc_chip_antenna.lyrdb`: `total=0` (runtime 1,130.31 s) |

## 2. Two Root Causes & Minimal Surgical Fixes

1. **Root Cause 1 — Layer-Map Format Mismatch (`GDS-017`, 689,351 false violations)**:
   - `icc2_v5.log` reported `Error: Wrong layer map file syntax at line 1. (GDS-017)` because the initial `sg13g2_icc2.map` used Cadence 4-column syntax (`Metal1 drawing 8 0`). ICC2 fell back to internal `sg13g2_s6.tf` `layerNumber` (`2..14`), streaming BEOL metals/vias onto FEOL/forbidden GDS layers (`Via1(3) -> biwind(3:0)`, `Via2(5) -> GatPoly(5:0)`, `Metal3(6) -> Cont(6:0)`, `TopMetal2(14) -> pSD(14:0)`).
   - **Fix**: Authored `checks/physical_s7/sg13g2_icc2_native.map` in official ICC2 native syntax (`[all|data|text] tool_layer[:purpose] gds_layer[:datatype]`) and streamed out with `-layer_map_format icc2 -units 1000 -output_pin all`.
2. **Root Cause 2 — Missing Standard-Cell Fillers (`NW.b`, 3,917 real violations)**:
   - Unfilled 1-site (`0.48 um`) gaps between standard cells broke NWell continuity below the `0.62 um` `NW.b` minimum spacing threshold.
   - **Fix**: `checks/physical_s7/s7_v6_fillers.tcl` inserts `sg13g2_fill_8/4/2/1` (`209,654` instances), explicitly connects `VDD`/`VSS` pins (avoiding `NDMUI-096` in a 5-rail non-UPF design), and runs `remove_stdcell_fillers_with_violation`.

## 3. Zero-Regression Proof (STA / LEC / Strict SDF)

- Exporting `routed.v6_filled.clean.vg` (excluding physical-only fillers) and diffing against frozen S7 v5 `routed.clean.vg` produces **0 non-comment difference lines**.
- All S7 v5 timing/functional signoff proofs remain 100% valid: 100 MHz 3-view PrimeTime STA (`func` Setup `+0.015751 ns` / Hold `+0.042072 ns`, `0` `PARA-006`, `0` added `false_path`), Formality `7,071 / 7,071` LEC, and `6 / 6` strict `-sdfmax` gate-level simulations.

## 4. Honest Disclosure of Remaining Pre-MPW Boundaries

1. **Non-precheck full-connectivity `NBL.f` (`6,215` items in `nbulay` table)**: Continuous NWell across shared-VDD double rows reaches `4.08 um` width (`> 3.0 um`), deriving `nBuLay_gen` within `< 0.50 um` of DFF PMOS active regions. Disabled in official `--precheck_drc`; confirm `nBuLay:block (32:21)` policy with foundry if running full-connectivity decks.
2. **Non-precheck foundry SRAM-internal markers** (`Sdiod.d` 914, `Sdiod.e` 914, `Cnt.c` 15): 100% internal to the foundry hard macro GDS `RM_IHPSG13_1P_256x64_c2_bm_bist.gds`.
3. **Dummy Metal/Active Density Fill (`density` 170 items) & Sealring**: Must be generated via official IHP fill/sealring scripts prior to actual MPW submission.
4. **KLayout Transistor-Level LVS (`run_lvs.py`)**: Not yet executed (requires 5-PG-domain Verilog-to-CDL netlist conversion); physical connectivity and logical equivalence are currently verified by ICC2 `check_lvs` (0 Short / 0 Open / 0 Floating) and Formality (7,071 / 7,071).
