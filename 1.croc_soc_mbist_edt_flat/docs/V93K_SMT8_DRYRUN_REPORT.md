# Croc SoC Example 1 — V93000 EXA Scale (SmarTest 8.7.4.1) STIL-to-.pat Conversion & Dry-Run Report

## 1. Four-Tier Independent Acceptance Matrix (Strict Boundaries)

| Acceptance Tier | Current Status | Verified Evidence & Scope |
|---|---|---|
| **1. Design & DFT Gate Simulation** | **PASS** | 12 BSCAN/MBIST transcripts 0 errors; Stuck-at & Transition full/sampled replay PASS; `hartinfo=0x00212380`; 6/6 strict `-sdfmax` gate simulations PASS on final S7 physical netlist |
| **2. Physical Implementation & Foundry DRC** | **Single-Corner + Precheck PASS** | 100 MHz 3-view PrimeTime STA (`0` `PARA-006`, `0` added `false_path`); Formality `7,071/7,071`; KLayout `0.30.14` `--precheck_drc` = **0** and `--antenna_only` = **0** on `croc_chip_v7.gds` |
| **3. V93000 SmarTest 8 Conversion, Build & Dry-Run** | **Verified Build + Smoke Run; Hardened V2 Ready** | `stil_to_smt8_pat.py` converts `stuck_3` (`278,964` symbols), `stuck_64` (`678,636` symbols), and `stuck_full` (`8,715,483` symbols) with **0 diffs** (dual-parser verified + 5/5 negative mutation traps); SmarTest `8.7.4.1` natively compiles `.abin/pattern/croc_chip_stuck.pat-gen` with **0 errors**, opens cleanly in Pattern Editor, and executes `CrocSmokeDryRun.prog` |
| **4. Physical Silicon Power-On Test** | **NOT EXECUTED** | No fabricated Croc silicon and no custom DUT loadboard; all tester operations strictly enforce `NO_POWER_SAFE` (`disconnect = true;`, zero DPS power channels) |

## 2. Native SmarTest 8.7.4.1 `.pat` Archive Schema & Verified Profiles

When standalone CLI STIL importers (`stil2pat` / `vtran`) are unavailable on a workstation, `checks/v93k_smt8/stil_to_smt8_pat.py` directly emits the native SmarTest 8.7.4.1 `.pat` ZIP container (`Program.sprg`, `Vectors.vec`, `Comments.cmt`, `PatternComment.txt`) and performs an independent disk round-trip verification across every cycle and pin:

| Profile | Chain + Data Patterns | Vectors / TesterCycles | Total Pin Symbols (`63` pins) | Round-Trip & Dual-Parser Diffs | Corruption Traps Caught |
|---|---|---:|---:|---:|---:|
| `stuck_3` (`3×3`, Len=102) | `37 + 3` (`0..2`) | `186 / 4,428` | `278,964` | **`0`** (`trace.csv` `4,428/4,428` `0` diffs) | **`5 / 5`** |
| `stuck_64` (`3×3`, Len=102) | `37 + 64` (`0..63`, dual-OCC) | `369 / 10,772` | `678,636` | **`0`** (`stil_pin_trace.py` `0` diffs) | **`5 / 5`** |
| `stuck_full` (`3×3`, Len=102) | `37 + 1,289` (`0..1288`) | `4,213 / 138,341` | `8,715,483` | **`0`** (`stil_pin_trace.py` `0` diffs) | **`5 / 5`** |
| `opt7_stuck_full` (`6×6`, Len=45) | `37 + 929` (`0..928`) | `3,104 / 45,696` (**`-67.0%`**) | `2,878,848` | **`0`** (`stil_pin_trace.py` `45,696/45,696` `0` diffs) | **`5 / 5`** |
| `opt7_reordered_stuck_full` (`6×6` reordered, Len=45) | `37 + 957` (`0..956`) | `3,199 / 47,023` (**`-66.0%`**) | `2,962,449` | **`0`** (`stil_pin_trace.py` `47,023/47,023` `0` diffs) | **`5 / 5`** |

The 5 automated negative tests verify 100% detection of: (1) single-cycle `H/L` compare flip, (2) masked `X` leaked to active `L` compare, (3) stealth `.pat` tail-unload truncation (`-102` cycles with matching `genVec` edit), (4) 1-cycle global vector shift, and (5) stealth STIL tail-unload truncation with rewritten `Total count` header.

## 3. Real SmarTest 8.7.4.1 Syntax & Binding Lessons Incorporated in `checks/v93k_smt8/project_template`

1. **Wavetable Tri-State / Midband Compare**: Receive edge `r1:` does not accept `'Z'`; high-Z/midband compare in SmarTest 8.7.4.1 uses **`T: d1:Z r1:M;`**.
2. **Pure-Digital `NO_POWER_SAFE` Isolation**: Power supply signals (`XPS256` / `dcVI`) are omitted from `CrocBoard.dbd`, `CrocSignalGroups.spec`, and `CrocLevelSafeDryRun.spec` so dry-run `IMeasurement` binding never checks out DPS power licenses (`DC_EK751_FG`) or allocates power supplies.
3. **Mandatory Level Assembly Under `disconnect = true;`**: Even when digital channels are kept physically open (`disconnect = true;`), SmarTest 8 measurement binding requires a nominal `set level` block (`vil=0.0 V; vih=1.8 V; vol=0.7 V; voh=1.1 V;`).
4. **Clock-to-Output (`T_co`) Strobe Note for Future Real-Silicon Bring-Up**: Because Croc SoC lacks an on-chip deskew PLL, S7 post-layout STA measured external functional `T_co = 12.02 ~ 19.36 ns`. The 40 ns slow-shift timing (`unused2_i` pulse at `20..30 ns`, next-cycle strobe at `+10 ns` = `30 ns` propagation window) has ample margin, whereas future 100 MHz at-speed external I/O strobes must be offset according to `checks/physical_s7/io_budget_table.csv` plus loadboard flight time.
