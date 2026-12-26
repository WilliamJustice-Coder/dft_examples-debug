# Croc SoC Example 1 — Opt-7 (`6×6` EDT + Physical Scan Reordering + ECO1 Closure) Scripts

This directory archives the sanitized Opt-7 DFT and physical-DFT co-optimization scripts validated end-to-end on the Croc SoC Example 1 design (`IHP SG13G2 130nm`).

> **Usage Note**: Because the mainline `1..5` directories remain locked to the `3×3` baseline for PR regression parity, the scripts below use standard step-directory relative paths (`../../tech`, `../tsdb_outdir`). Copy each script into its corresponding `1.insert_bscan_mbist/` .. `5.generate_atpg_patterns/` directory (or into an isolated working copy) before running.

## Mainline DFT Optimizations (`6×6` EDT + Timing-Aware TPI + Dual-Window & Dual-LP ATPG)
- `run_insert_bscan_mbist`: Step 1 — BSCAN (`max_segment_length=30`) + MBIST insertion with 6-in/6-out unidirectional EDT pad allocation (`unused3..5_i, uart_rx_i, fetch_en_i, ref_clk_i` -> `unused4..7_o, unused2..3_o`).
- `run_insert_occ_edt`: Step 2 — `6×6` EDT (`200` internal chains, max length `30`, `ScanLength=45`) + dual-domain OCC + `ShiftPowerOptions` (`15%` low-power shift switching target).
- `to_dc_synthesis.tcl` & `dot_synopsys_dc.setup`: Step 3 — Synopsys DC synthesis with real SRAM macro linking (`LINKED_SRAM_INSTANCES=2`, `0` GTECH/FFGEN) and automated export of `766` timing-critical cells for Timing-Aware TPI protection.
- `run_scan_insertion`: Step 4 — `100/100` Timing-Aware TPI (protecting `766` critical cells) + `200`-chain scan insertion (`max_length=30`).
- `stuck.do`, `stuck_dual_lp.do`, `stuck_3detect.do`, `transition.do`, `transition_dual_window.do`, `transition_jtag12_topup.do`, `trans_dual_lp.do`: Step 5 — 7 ATPG modes (`-67.0%` stuck TesterCycles `45,696` vs `138,341`; `-68.8%` dual-window transition cycles `171,321` vs `548,641`; dual-LP shift Peak WSA `<15.5%` stuck / `<19.9%` transition).
- `croc_test_clocks.tcl`: Clean functional/test clock definitions for PrimeTime STA.

## Physical Scan Reordering & Signoff Helpers
- `generate_scandef.py`: Generates IEEE DEF 5.8 `SCANDEF` (`196` chains / `5,594` `FLOATING` bits, forbidding non-scan `dfrbp*/D` pins as `+ STOP` to preserve Formality equivalence). Paired with ICC2 2-opt TSP scan chain reordering (`-20.3%` pure scan Manhattan length, `196/196 VALIDATED`).
- See `../../docs/OPT7_6X6_PHYSICAL_CLOSURE_REPORT.md` and `../../docs/V93K_SMT8_DRYRUN_REPORT.md` for full quantitative closure tables and strict four-tier acceptance boundaries.
