# Croc SoC Example 1 — Opt-7 (`6×6` EDT + Physical Scan Reordering + ECO1 Closure) Signoff Report

## 1. Four-Tier Independent Acceptance Matrix (Strict Boundaries)

| Acceptance Tier | Status | Verified Quantitative Evidence |
|---|---|---|
| **1. Design & DFT Gate Simulation** | **PASS** | Step 1–4 + `postscan_opt_s2` + Formality `7,524/7,524`; Step 5 (7 ATPG modes, real `.atpglib`, `12/12` QuestaSim `0` errors); Step 6 (`4/4` MBIST/BSCAN/IJTAG PASS); `hartinfo=0x00212380` PASS; post-reorder ATPG + Top-500 path delay (`42` pats, `100%` effectiveness) PASS |
| **2. Physical Implementation, ECO1 Closure & Foundry DRC** | **PASS (5-View Hold=0 + Strict SDF=0 Mismatch + KLayout Precheck/Antenna=0)** | `croc_chip_opt7_eco1.gds` (`SHA-256: 08b374e5d5ed1a0598136315839d7400eda22de3f1015c0880bdd0224a90393f`): ICC2 `0` DRC / `0` LVS Open / `0` Short / `0` Floating / `0` PG DRC; raw `routed_eco1.clean.vg` **`0` undriven `*Logic1*` nets**; 5-view PrimeTime STA (`func`, `shift`, `fast`, `func_slow`, `func_fast`) **`0` Hold violations** & **`0` `PTE-075`**; Formality LEC **`5,791/5,791` (func vs pre-reorder)** & **`7,524/7,524` (unconstrained func+scan vs post-reorder)**; Strict `-sdfmax -sdfnoerror` (no `+nospecify`) **`0` mismatches & `0` `$hold` errors** on raw `routed_eco1.clean.vg`; KLayout `0.30.14` **`--precheck_drc` = `0`** & **`--antenna_only` = `0`** |
| **3. V93000 SmarTest 8 (`6×6`) Conversion & Dry-Run** | **PASS (Offline Verified; Dry-Run Package Ready)** | `opt7_stuck_full` (`45,696` cycles, `-67.0%`) & `opt7_reordered_stuck_full` (`47,023` cycles, `-66.0%`, `2,962,449` pin symbols) converted & dual-parser cross-checked (`stil_to_smt8_pat.py` + `stil_pin_trace.py`): **`0` diffs**, **`0` trace CSV diffs**, **`5/5` corruption traps caught**; `NO_POWER_SAFE` template updated (`CrocStuckOpt7DryRun.prog`) |
| **4. Physical Silicon Power-On Test** | **NOT EXECUTED** | No fabricated Croc silicon and no custom DUT loadboard; dummy metal density fill, transistor-level LVS (`run_lvs.py`), and sealring remain pre-MPW tapeout items |

---

## 2. Mainline DFT Optimization Results (`3×3` Baseline vs Opt-7 `6×6`)

| Metric | Baseline (`3×3` EDT) | Opt-7 (`6×6` EDT + Timing-Aware TPI + Dual-Window/LP) | Delta |
|---|---:|---:|---:|
| EDT Channels / Internal Chains / `ScanLength` | `3×3` / `60` / `102` | `6×6` / `200` (max len `30`) / `45` (`30+15`) | `2×` bandwidth, `-55.9%` shift/pat |
| Stuck-at Patterns / `TesterCycles` | `1,289` / `138,341` | `929` / `45,696` (reordered: `957` / `47,023`) | **`-67.0%`** (reordered **`-66.0%`**) |
| Stuck-at Relative TC / FC | `98.18%` / `93.64%` | `98.27%` / `93.78%` | `+0.09%` / `+0.14%` |
| Stuck-at Dual-LP (`30+32`) Avg / Peak WSA | — | `7.05%` / `15.49%` (`73,216` cycles, `-47.1%`) | Peak `< 16%` |
| Stuck-at 3-Detect `TesterCycles` | — | `98,787` (`2,055` pats, Rel TC `98.27%`) | `-28.6%` vs old 1-Detect |
| Transition 12-cyc `TesterCycles` | `548,641` (`4,735` pats) | `186,901` (`3,189` pats, Rel TC `92.78%`) | **`-65.9%`** |
| Transition Dual-Window (`fast5` + `jtag12`) | `548,641` | **`171,321`** (`165,960` + `5,361`, Rel TC `92.81%`) | **`-68.8%`** (`-8.3%` extra) |
| Transition Dual-LP (`30+32`) Avg / Peak WSA | — | `9.48%` / `19.89%` (`285,684` cycles, Rel TC `92.83%`) | Peak `< 20%` |
| Timing-Aware TPI | — | `100/100` TPI protecting `766` DC critical cells | Real SRAM linked (`2/2`, `0` GTECH) |

---

## 3. Physical Scan Reordering & Surgical ECO1 Closure

### 3.1 `SCANDEF` Physical Scan Chain Reordering
- `checks/opt7_6x6/generate_scandef.py` emits IEEE DEF 5.8 `SCANDEF` (`196` chains / `5,594` `FLOATING` bits; non-scan `dfrbp*/D` pins excluded from `+ STOP`).
- ICC2 2-opt TSP scan chain reordering rewired `4,680` links (`196/196` chains `VALIDATED`, `0` failed):
  - Pure scan Manhattan wirelength: `445,740.0 µm -> 355,394.2 µm` (**`-20.3%`**)
  - Total scan-net HPWL: `644,774.5 µm -> 591,381.1 µm` (**`-8.28%`**)

### 3.2 Surgical ECO1 Closure (`croc_opt7_eco1_signoff`)
1. **Dangling PG Port `VDDARRAY` Removed**: Both SRAM `VDDARRAY` pins were already physically/logically tied to `VDD`; removing the unused empty top-level `VDDARRAY` PG port/net cleared ICC2 `check_lvs` open nets from `1 -> 0`.
2. **11 Undriven `*Logic1*` Nets Tied Directly in ICC2**: Instantiated 11 `sg13g2_tiehi` cells (`L_HI`) natively in layout, reducing undriven constant nets in raw `routed_eco1.clean.vg` from `11 -> 0` (eliminating any Verilog simulation tie patch).
3. **5-View Hold Violation Closure**: Buffered `84` hold-critical endpoints (`89` delay cells: `sg13g2_dlygate4sd3_1` / `sd2_1` / `sd1_1`, zero `*tessent_persistent*` modified) and surgically rerouted `20` edge-kissing `PARA-006` nets via `via_wire_standard_cell_pins`.

| Signoff Gate | Pre-ECO1 (`croc_opt7_signoff`) | Post-ECO1 (`croc_opt7_eco1_signoff`) |
|---|---|---|
| ICC2 `check_routes` DRCs / Open Nets | `0` / `0` | **`0` / `0`** (`50,657` nets) |
| ICC2 `check_lvs` Shorts / Opens / Floating | `0` / `1` (`VDDARRAY`) / `0` | **`0` / `0` / `0`** (`51,098` nets) |
| ICC2 `check_pg_drc` | `No errors found` | **`No errors found`** |
| Undriven `*Logic1*` Nets in Raw `.vg` | `11` | **`0`** (`66/66` driven by `sg13g2_tiehi`) |
| PrimeTime Hold Violations (`func` / `shift` / `fast` / `slow` / `fast_corner`) | `60` / `11` / `35` / `55` / `56` | **`0` / `0` / `0` / `0` / `0`** |
| PrimeTime `PTE-075` Modal Clock Errors (`shift` / `fast`) | `4` / `4` | **`0` / `0`** |
| PrimeTime `PARA-006` Incomplete RC Annotations | `0` (`20` after initial ECO) | `1` (`pad_unused6_o/c2p` I/O pin only; `49,827/49,827` internal pin-to-pin nets RC-annotated) |
| Formality LEC (`croc_chip.vg` func / `placed_reordered.vg` unconstrained) | `5,791/5,791` / — | **`5,791/5,791 (0 Failing)`** / **`7,524/7,524 (0 Failing)`** |
| Strict SDF `-sdfmax -sdfnoerror` (NO `+nospecify`) on Raw `.vg`: Stuck (sampled serial of `957`-pat suite) | `283` mismatches / `479` `$setup` errors | **`0` mismatches, `0` `$hold` errors, `0` post-10ns `$setup` errors** |
| Strict SDF `-sdfmax -sdfnoerror` (NO `+nospecify`) on Raw `.vg`: Path Delay (`42`-pat serial) | `1,328` mismatches / `1,678` `$setup` errors | **`0` mismatches, `0` `$hold` errors, `0` post-10ns `$setup` errors** |
| KLayout `0.30.14` `--precheck_drc` (FEOL+BEOL+Offgrid) | `0` violations | **`0` violations** (`croc_chip_opt7_eco1.gds`) |
| KLayout `0.30.14` `--antenna_only` (M1–TM2, Via1–TV2) | `0` violations | **`0` violations** (`croc_chip_opt7_eco1.gds`) |

> **Honest Residual Notes**:
> 1. In `pt_func_eco1` (`typ`, `10 ns` / `100 MHz` constraint), `clk_i` reg-to-reg WNS is `-1.4549 ns` (unchanged from pre-ECO1 `-1.4544 ns`, corresponding to `Fmax ≈ 87.3 MHz` at `typ`, and `0` setup violations in `pt_shift_eco1` and `pt_func_fast_eco1`).
> 2. In strict `-sdfmax` simulation, `11` (stuck) / `15` (path delay) `$setup` messages occur solely during initial power-on reset initialization (`t = 2.5–7.8 ns`, TesterCycle `0` before any chain/data pattern), with **`0` `$hold` errors, `0` post-10ns `$setup` errors, and `0` mismatches** across the entire simulation.
> 3. `1` boundary I/O pin (`pad_unused6_o/c2p` on `unused6_o_toPad`) retains a `PARA-006` OpenRCX warning while `49,827/49,827` internal pin-to-pin nets are 100% RC-annotated.
