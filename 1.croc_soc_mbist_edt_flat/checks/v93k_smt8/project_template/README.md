# Croc_DFT_V2 — SmarTest 8.7.4.1 NO_POWER_SAFE Pure-Digital Project Template

This directory contains a sanitized, pure-digital Advantest V93000 SmarTest `8.7.4.1` Eclipse/Work Center project template for Croc SoC Example 1 (`63` digital pins on `PS5000`, zero DPS power channels, `disconnect = true;` safe dry-run mode).

## Key Contents
- `src/common/CrocBoard.dbd` & `CrocSignalGroups.spec`: 63 digital signal mappings (`PS5000` pogoblocks `210/610/214/614`); zero DPS power supply pins.
- `src/timing/CrocTimingEqn.spec` & `CrocTimingWtb.spec`: 40 ns nominal STIL waveform table (`T: d1:Z r1:M;` midband compare).
- `src/level/CrocLevelSafeDryRun.spec`: Nominal `levelSet_dryrun` (`vil=0.0 V`, `vih=1.8 V`, `vol=0.7 V`, `voh=1.1 V`) with `disconnect = true;` enforced across `ALL_digital`.
- `src/pattern/croc_chip_stuck.pat` (`4,428` cycles, 3x3), `croc_chip_stuck_64.pat` (`10,772` cycles, 3x3 dual-domain OCC), and `croc_reordered_stuck.pat` (`47,023` cycles, Opt-7 6x6 EDT full reordered stuck-at, `ScanLength=45`, `-66.0%` TesterCycles vs 3x3 full `138,341`): all generated and dual-parser verified by `../stil_to_smt8_pat.py` + `../../stil_pin_trace.py` (`diffs = 0`, `trace_csv_diffs = 0`).
- `src/testPrograms/`: `CrocSmokeDryRun.prog`, `CrocStuckDryRun.prog`, `CrocStuck64DryRun.prog`, and `CrocStuckOpt7DryRun.prog`.

See `../../../docs/V93K_SMT8_DRYRUN_REPORT.md` for full conversion verification metrics and four-tier acceptance boundaries.
