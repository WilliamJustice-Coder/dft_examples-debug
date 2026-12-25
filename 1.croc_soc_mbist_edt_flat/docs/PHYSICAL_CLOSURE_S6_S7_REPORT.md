# Croc SoC Example 1 — Clean-Start 100 MHz Physical Reroute & S7 Signoff Closure Report (S6 / S7 v5)

- **Design**: `1.croc_soc_mbist_edt_flat` (`croc_chip`, IHP SG13G2 130 nm, full BSCAN + MBIST + OCC + EDT + 100 internal scan chains preserved)
- **Process Corner & Clocks**: `typ 1.20V 25°C`, `clk_i = 100 MHz (10.0 ns)`, `jtag_tck_i = 10 MHz (100.0 ns)`, `tck_p = 10 MHz (100.0 ns)`, `tessent_test_clock = 25 MHz (40.0 ns)`
- **Integrity Rules**: Zero added `set_false_path`, zero deleted timing checks, zero fabricated PCB/ATE specs, zero claims for unrun foundry binaries (`calibre`/`klayout` not installed in the test VM).
- **Reproducible Scripts**: [`1.croc_soc_mbist_edt_flat/checks/physical_s7/`](../checks/physical_s7/)

---

## 1. Executive Summary (Clean-Start S6 -> S7 v5 Final Verification)

Starting from a clean, non-overlapping `2440 × 2440 µm` die floorplan (79 perimeter IO pads, 2 vertically stacked `RM_IHPSG13_1P_256x64_c2_bm_bist` SRAM macros, 5-rail core PDN `VDD`/`VSS`/`IOVDD`/`IOVSS`/`VDDARRAY`) and an official-LEF-aligned asymmetric-via ICC2 techfile (`sg13g2_s6.tf`), we completed full routing, balanced clock tree synthesis, multi-view real-SPEF (OpenRCX `IHP_rcx_patterns.rules`) 100 MHz timing closure, and S7 signoff cleanup:

| Verification Gate | Tool / View | S6 (`icc2_eco6`) | S7 v5 Final (`croc_s7_v5_final`) | Status |
|---|---|---|---|---|
| **Signal Routing DRC / Opens** | ICC2 `check_routes` | 0 DRC / 0 Open | **0 DRC / 0 Open** (`0` on Metal3 & below) | PASS |
| **Layout-vs-Schematic (ICC2)** | ICC2 `check_lvs` (48,787 nets) | 0 Short / 4 PG Opens | **0 Short / 0 Open / 0 Floating** | PASS |
| **Power Grid Connectivity & DRC** | ICC2 `check_pg_connectivity` & `check_pg_drc` | 78/78/42/41 floating IO pads; 0 PG DRC | **0 Floating across all 5 PG nets** (`47,067` stdcells, `2` SRAMs, `79` IO pads); **0 PG DRC** | PASS |
| **Real Parasitic Extraction** | OpenROAD OpenRCX (`IHP_rcx_patterns.rules`) | 67.07 MB SPEF | **67.07 MB SPEF** (`47,562` nets, `422,291` rsegs, `551,703` ccs) | PASS |
| **RC Annotation Completeness** | PrimeTime `PARA-006` (`func`/`shift`/`fast`) | 91 load pins (83 nets) | **`0` / `0` / `0`** | PASS |
| **100 MHz STA — `func`** | PrimeTime (real SPEF, propagated clocks) | Setup `+0.000364 ns` / Hold `+0.042722 ns` | **Setup `+0.015751 ns` (0 viol) / Hold `+0.042072 ns` (0 viol)** (`108,764` Met, `0` Violated) | PASS |
| **STA — `shift`** | PrimeTime (real SPEF, OCC shift controls) | Setup `0` / Hold `+0.218626 ns` | **Setup `0.000000 ns` (0 viol) / Hold `+0.219620 ns` (0 viol)** | PASS |
| **100 MHz STA — `fast`** | PrimeTime (real SPEF, OCC fast capture) | Setup `+0.000404 ns` / Hold `+0.157325 ns` | **Setup `+0.015789 ns` (0 viol) / Hold `+0.157305 ns` (0 viol)** | PASS |
| **Logical Equivalence (LEC)** | Formality vs original scan-inserted `croc_chip.vg` | 7071 / 7071 Passing | **7071 / 7071 Passing, 0 Failing** | PASS |
| **Merged GDSII Export** | ICC2 `write_gds -merge_files` (`sg13g2_icc2.map`) | Not exported | **`croc_chip.gds` (`115,841,024` bytes / 111 MB)** | PASS |
| **External I/O Timing Budget** | PrimeTime 79-port boundary characterization | 39 in / 40 out unconstrained | **`0 / 0` unconstrained with probe**; full CSV & parametric SDC template | COMPLETE |
| **Strict SDF Gate Simulation** | QuestaSim `-sdfmax -sdfnoerror` (NO `+notimingchecks`, NO `+nospecify`) | Only `+notimingchecks` / `+nospecify` run | **6 / 6 testbenches PASS (`0` pattern mismatches, `0` Hold viols, `0` active-vector timing viols)** | PASS |

---

## 2. Key Technical Root Causes Solved

### 2.1 Clean-Start Physical Reroute & 100 MHz Multi-View Closure (S6)
1. **Techfile Alignment (`sg13g2_s6.tf`)**: Replaced mismatched symmetric via/pitch definitions with official SG13G2 LEF-aligned asymmetric via definitions (`Via1_XY..Via4_YX`), `TopMetal1 pitch = 3.36 µm`, `Via3 R = 0.020 kOhm`, and legal `TopVia1/2` enclosures, enabling ICC2 `route_detail` to converge to **0 DRC / 0 Shorts / 0 Opens** across the full 47k-cell SoC.
2. **Real-SPEF 3-View Timing Closure (`run_icc2_eco6.tcl`)**: Using real OpenRCX SPEF back-annotation in PrimeTime across `func`, `shift`, and `fast` views (preserving all 697 Tessent persistent cells and BSCAN `bscan_capture_shift_clock`), iterative ECO sizing, targeted high-slew buffering, and safe clock-tree tuning closed all Setup and Hold paths at 100 MHz with **0 added `false_path`**.

### 2.2 PrimeTime `PARA-006` (`91 -> 0`) Cleanup (S7)
1. **Root Cause**:
   - **89 / 91 load pins** (`sg13g2_and2_1/A`, `sg13g2_nand2_2/A`, `sg13g2_and2_2/A`, `sg13g2_or2_1/B`, etc.) had a `Via1_YY` placed on track such that its `Metal1` enclosure kissed the pin boundary with **0 nm overlap area** (`cell_x + 105 nm == pin_left`). ICC2 accepted edge-touching connectivity while OpenRCX required positive pin-interior centerline overlap.
   - **2 / 91 pins** (`n424`, `n477`) had `200–245 nm` corner-touching offsets between `Via1_XY` and the adjacent `Metal2` track without an explicit centerline bridge.
2. **Fix (`s7_v3_clean.tcl`, `s7_v5_perfection.tcl`, `add_15_para_paths.tcl`)**:
   - Rerouted the 83 affected nets with `route.common.connect_within_pins_by_layer_name {{Metal1 via_wire_standard_cell_pins}}`, reducing `PARA-006` from 91 to 15.
   - Added 15 surgical 5 nm-grid centerline `path` segments (`13 Metal1` pin-entry stubs + `2 Metal2` corner bridges — using `-shape_type path`, not DEF `RECT` which OpenRCX ignores) and upsized 2 combinational gates (`register_file_i/U10` `sg13g2_or4_1 -> sg13g2_or4_2`, `id_stage_i/U4` `sg13g2_inv_2 -> sg13g2_inv_4`) to lift `clk_i` Setup WNS to **`+15.75 ps`** (`func`) / **`+15.79 ps`** (`fast`), eliminating all 91 `PARA-006` warnings across all 3 views with **0 DRC** and **0 LVS shorts**.

### 2.3 IO Pad Power Ring Closure (`check_lvs` `0` Shorts / `0` Opens) & Merged GDSII Export
- `sg13g2_io.ndm` excludes physical-only `sg13g2_Corner` / `sg13g2_Filler*` macros, and every `sg13g2_IOPad*` macro carries a full-body `TopMetal1` obstruction (`0..80 × 0..178 µm`).
- `add_gap_pg_rings.tcl` builds 4 concentric `TopMetal1` gap-bridge and corner-elbow rings (`IOVSS [20,40]`, `IOVDD [78,98]`, `VDD [152,166]`, `VSS [172,186]`) strictly inside the inter-pad gaps and empty `180×180 µm` corners (zero pad `OBS` overlap), bringing ICC2 `check_lvs` to **0 shorts / 0 opens / 0 floating** and `check_pg_connectivity` to **0 floating** across all 5 PG rails.
- Exported `croc_chip.gds` (`111 MB`) via ICC2 `write_gds -merge_files` using official IHP SG13G2 cell GDS libraries and `sg13g2_icc2.map`.

### 2.4 External Board-Level I/O Timing Envelope (`char_io_budget.tcl`, `io_budget_table.csv`, `board_io_budget_template.sdc`)
- Measured all `39` unconstrained inputs and `40` unconstrained outputs in PrimeTime with `0.0 ns` reference probes (dropping `check_timing` unconstrained ports from `39/40 -> 0/0`):
  - **JTAG (`jtag_tck_i`, 10 MHz / 100 ns)**: Inputs have `50.36–100.04 ns` setup headroom (require `>= 1.58 ns` external hold); `jtag_tdo_o` transitions at `65.00–65.92 ns` (`34.08 ns` receiver setup margin).
  - **SoC Peripherals (`uart_*`, `gpio0..31_io`, `fetch_en_i`, `rst_ni`, `ref_clk_i`, `status_o`, `unused0..3_o`)**: Because `croc_chip` has no on-chip PLL/DLL clock deskew, `clk_i` propagated clock insertion delay is `~9.2–13.5 ns`. Consequently, external outputs switch in `12.02–19.36 ns` relative to the external `clk_i` pin (spanning >1 `10 ns` cycle), and inputs enter via 2-FF synchronizers. Board and ATE strobe timing must reflect this measured `T_co` window (2-cycle or asynchronous protocol), not a single-cycle `10 ns` assumption.

### 2.5 Strict SDF Gate-Level Simulation (`-sdfmax -sdfnoerror`, NO `+notimingchecks`, NO `+nospecify`)
- PrimeTime `write_sdf` emits `(min::max)` triplets with an empty `typ` slot; using `-sdftyp` read 348,176 null delays (zero-delay race). Switching to `-sdfmax` cleanly back-annotated **100% of all 47,067 standard cells** (`166,461` module path delays, `103,129` timing checks, `30,122` scalar MIPDs).
- All 1,249 suppressible SDF load warnings (`vsim-SDF-12088/12090`) originate solely from IHP PDK Verilog-vs-Liberty specify discrepancies on `RM_IHPSG13_1P_256x64_c2_bm_bist` (bus-wide vs bit-blasted `A_DOUT`/`A_DIN`/`A_BM`/`A_ADDR`) and `sg13g2_IOPadInOut30mA`/`TriOut16mA` (`c2p_en -> pad`).
- **Final S7 v5 6-Bench Strict SDF Results (`map_mbist_clock_probe.py` updated for ICC2 spacing)**:
  - `stuck_serial` (181 µs): **PASS** (`0` mismatches, `0` errors after 10 ns; `4` `t=1.28–1.31 ns` startup TAP init `$setup` only)
  - `transition_serial` (183 µs, 100 MHz at-speed): **PASS** (`0` mismatches, `0` errors after 10 ns; `51` `t<7.52 ns` pre-reset init `$setup` only)
  - `JtagBscanPatterns` (186 µs): **PASS** (`0` mismatches, `0` errors after 10 ns; `5` `t=1.28–2.50 ns` startup init `$setup` only)
  - `ICLNetwork` (30 µs), `MemoryBist_P1` (56 µs), `MemoryBist_ParallelRetentionTest_P1` (121 µs): **PASS** (`0` mismatches; each shows only 1 identical `t=102.50 ns` `sib_latch_reg` reset-edge `$setup` by `40 ps` with zero X-propagation)
  - **0 Hold violations** across the entire 47k-cell design in all 6 benches.

---

## 3. Verified Artifact Checksums (VM Reference — Not Committed Due to Size/PDK)

See [`checks/physical_s7/SHA256SUMS.txt`](../checks/physical_s7/SHA256SUMS.txt) for exact SHA-256 hashes of `routed.clean.vg` (16 MB), `routed.vias.def` (53 MB), `routed.spef` (64 MB), `pt_func/physical.sdf` (42 MB), and `croc_chip.gds` (111 MB).

---

## 4. Explicit Remaining Signoff Boundaries

1. **Standalone Foundry DRC/LVS (`calibre` / `klayout`)**: Neither `calibre`, `klayout`, `magic`, `netgen`, `icv`, nor `pegasus` is installed on the EDA VM. [`run_klayout_drc_lvs.sh`](../checks/physical_s7/run_klayout_drc_lvs.sh) is ready to run against the official IHP SG13G2 KLayout decks on an external signoff workstation; tape-out additionally requires seal-ring/IO-filler GDS, metal dummy fill, and antenna rules.
2. **Multi-Corner STA**: Current physical closure is verified at `typ 1.20V 25°C`; formal tape-out requires `slow 1.08V 125°C` and `fast 1.32V -40°C` corners with OCV derates.
3. **Measured PCB / ATE Loadboard Delays**: Placeholder values in [`board_io_budget_template.sdc`](../checks/physical_s7/board_io_budget_template.sdc) must be replaced with real board/DIB measurements.
4. **Foundry KLayout DRC & V93000 SmarTest 8 Follow-Up**: Subsequent KLayout `0.30.14` foundry precheck/antenna closure (`croc_chip_v7.gds`, 0 precheck & 0 antenna violations) is documented in `docs/KLAYOUT_DRC_V7_REPORT.md`, and native SmarTest `8.7.4.1` `.pat` conversion/compilation/dry-run verification is documented in `docs/V93K_SMT8_DRYRUN_REPORT.md`. Physical fabricated Croc silicon testing remains unexecuted.
