#!/usr/bin/env python3
"""DFT-008: Build traceable V93000 / SmarTest 8 offline preparation bundle (pre-conversion readiness only).

Strictly separates offline source/reference preparation from site-dependent V93000 resources:
- Freezes pin list, directions, DFT roles, STIL waveform events, H/L/X/T/Z semantics, and sample SHA-256s
  directly from verified Croc Example 1 stuck-at and transition STIL files.
- Leaves all site-specific electrical/hardware fields explicitly marked TBD_BY_SITE_ENGINEER
  (NEVER fabricates SmarTest 8 version, licenses, voltage levels, pin-card numbers, or conversion logs).
- Gates transition pattern V93000 conversion behind archived DFT-006 evidence and site fast-clock architecture.
"""

from __future__ import annotations

import argparse
import tempfile
import csv
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Dict, List

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import stil_pin_trace as spt  # noqa: E402


PIN_ROLES = {
    "clk_i": "SOC_FAST_CLOCK_10NS (omitted in transition STIL; free-running/OCC fast clock)",
    "jtag_tck_i": "SOC_DEBUG_JTAG_CLOCK_100NS (distinct from BSCAN tck_p; omitted in transition STIL)",
    "ref_clk_i": "SOC_REF_CLOCK_INPUT",
    "rst_ni": "SOC_ASYNC_RESET_N",
    "jtag_trst_ni": "SOC_DEBUG_JTAG_TRST_N",
    "jtag_tms_i": "SOC_DEBUG_JTAG_TMS",
    "jtag_tdi_i": "SOC_DEBUG_JTAG_TDI",
    "jtag_tdo_o": "SOC_DEBUG_JTAG_TDO (distinct from BSCAN tdo_p; omitted in transition STIL)",
    "uart_rx_i": "SOC_UART_RX",
    "uart_tx_o": "SOC_UART_TX (omitted in transition STIL)",
    "fetch_en_i": "SOC_CORE_FETCH_EN",
    "status_o": "SOC_STATUS_OUT (omitted in transition STIL)",
    "unused0_i": "DFT_SCAN_EN (scan_en)",
    "unused1_i": "DFT_EDT_UPDATE (edt_update)",
    "unused2_i": "DFT_TEST_CLOCK (ScanMasterClock, input_time_gen_1 20ns-30ns pulse)",
    "unused3_i": "DFT_EDT_CH1_SCAN_IN (paired with unused4_o, ScanLength=102)",
    "unused4_i": "DFT_EDT_CH2_SCAN_IN (paired with unused5_o, ScanLength=102)",
    "unused5_i": "DFT_EDT_CH3_SCAN_IN (paired with unused6_o, ScanLength=102)",
    "unused4_o": "DFT_EDT_CH1_SCAN_OUT (primary P0 compare pin, output_time_gen_0 @ 10ns)",
    "unused5_o": "DFT_EDT_CH2_SCAN_OUT (output_time_gen_0 @ 10ns)",
    "unused6_o": "DFT_EDT_CH3_SCAN_OUT (output_time_gen_0 @ 10ns)",
    "tms_p": "BSCAN_IJTAG_TAP_TMS",
    "trst_p": "BSCAN_IJTAG_TAP_TRST",
    "tdi_p": "BSCAN_IJTAG_TAP_TDI",
    "tck_p": "BSCAN_IJTAG_TAP_TCK (distinct from jtag_tck_i, input_time_gen_1 20ns-30ns pulse)",
    "tdo_p": "BSCAN_IJTAG_TAP_TDO (distinct from jtag_tdo_o, output_time_gen_1 @ 29ns)",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_stil_signal_names(stil_path: Path) -> Dict[str, str]:
    txt = spt.strip_comments_preserve_lines(stil_path.read_text(encoding="utf-8"))
    blk, _, _ = spt.extract_block(txt, r"\bSignals\s*\{", "Signals")
    return dict(re.findall(r'"([^"]+)"\s+(In|Out|InOut)\s*;', blk))


from croc_evidence_root import package_root, REG_REL
from croc_evidence import verify_files, verify_replays, verify_postshift, require
from cycle_compare import export_canonical_source


def build(B, out_dir):
    hashes = verify_files(B)
    from timing.audit_timing_eco import parse_dc_summary, parse_check_ports
    reg = B / REG_REL
    gaps = parse_check_ports(reg / "croc_sta.CFI5iwEv/synth/check.rpt")
    timing = {
        "worst_setup_ns": parse_dc_summary(reg / "dc.log")["synth"]["worst_setup_ns"],
        "missing_input_delay": len(gaps["missing_input_delay_ports"]),
        "unconstrained_max": len(gaps["unconstrained_max_endpoints"]),
    }
    require((timing["worst_setup_ns"], timing["missing_input_delay"], timing["unconstrained_max"])
            == (-576.3075, 37, 40), "unexpected baseline timing evidence")
    evidence = verify_replays(B)
    pulse = verify_postshift(B / REG_REL, B / "work/DFT-006/vm_20261218")
    stil_3 = B / "xiazai/dft_examples_pr/DFT工程/DFT-002/croc_chip_stuck.stil"
    stil_64 = B / "xiazai/dft_examples_pr/DFT工程/证据/regression_2018/dft93k_02/run/5.generate_atpg_patterns/patterns/croc_chip_stuck.stil"
    stil_full_stuck = B / "xiazai/dft_examples_pr/Croc_第二轮_20261217/regression_2018/1.croc_soc_mbist_edt_flat/5.generate_atpg_patterns/patterns/croc_chip_stuck.stil"
    stil_full_trans = B / "xiazai/dft_examples_pr/Croc_第二轮_20261217/regression_2018/1.croc_soc_mbist_edt_flat/5.generate_atpg_patterns/patterns/croc_chip_transition.stil"
    vg_main = B / "xiazai/dft_examples_pr/Croc_第二轮_20261217/regression_2018/1.croc_soc_mbist_edt_flat/tsdb_outdir/dft_inserted_designs/croc_chip_gate.dft_inserted_design/croc_chip.vg"

    reports = {}
    for profile, path in (("stuck_3", stil_3), ("stuck_64", stil_64), ("stuck_full", stil_full_stuck)):
        _, report = spt.parse_and_expand(path, "unused4_o")
        require(spt.check_profile(report, profile, verify_sha256=True) is None, profile)
        reports[profile] = report
    rep_3, rep_64 = reports["stuck_3"], reports["stuck_64"]
    refs = {}
    for profile, path in (("stuck_3", stil_3), ("stuck_64", stil_64)):
        csv_name = f"src_{profile}_all_63.csv"
        meta_name = f"src_{profile}_all_63.meta.json"
        meta = export_canonical_source(path, out_dir / csv_name, out_dir / meta_name,
                                       "all_63", None, profile, True)
        require(meta["pin_count"] == 63 and meta["total_rows"] == 63 * meta["total_cycles"], profile)
        meta["csv_file"] = csv_name
        (out_dir / meta_name).write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        refs[profile] = {"all_63": csv_name, "meta": meta_name, "csv_sha256": meta["csv_sha256"]}

    # Parse pin lists & signal groups directly from stuck-at and transition STIL
    raw_s3 = stil_3.read_text(encoding="utf-8")
    txt_s3 = spt.strip_comments_preserve_lines(raw_s3)
    stuck_sigs = spt.parse_signals(txt_s3, raw_s3)
    stuck_groups, _ = spt.parse_signal_groups(txt_s3, raw_s3, stuck_sigs)
    trans_sigs = parse_stil_signal_names(stil_full_trans)

    require(len(stuck_sigs) == 63 and len(trans_sigs) == 53, "unexpected pin counts")
    omitted_in_trans = sorted(set(stuck_sigs) - set(trans_sigs))
    require(omitted_in_trans == sorted([
        "clk_i", "jtag_tck_i", "jtag_tdo_o", "uart_tx_o", "status_o",
        "unused0_o", "unused1_o", "unused2_o", "unused3_o", "unused7_o",
    ]), "unexpected transition exclusions")

    pin_rows: List[Dict] = []
    for idx, (pname, pdir) in enumerate(stuck_sigs.items()):
        if pdir == "In":
            tg = "input_time_gen_1" if pname in stuck_groups["input_time_gen_1"] else "input_time_gen_0"
            wf = spt.EXPECTED_WAVEFORMS[tg]
        elif pdir == "Out":
            tg = "output_time_gen_1" if pname in stuck_groups["output_time_gen_1"] else "output_time_gen_0"
            wf = spt.EXPECTED_WAVEFORMS[tg]
        else:
            tg = "_bidi_"
            wf = spt.EXPECTED_WAVEFORMS["_bidi_"]

        if pname in PIN_ROLES:
            role = PIN_ROLES[pname]
        elif pname.startswith("gpio"):
            role = "SOC_GPIO_BIDI (output_pad_disable=1 during ATPG; tester drives 0/1 in capture, X in shift)"
        else:
            role = "SOC_EXTERNAL_OUTPUT (omitted in transition STIL)"

        pin_rows.append({
            "pin_index_stuck": idx,
            "pin_name": pname,
            "direction": pdir,
            "in_stuck_stil": "yes",
            "in_transition_stil": "yes" if pname in trans_sigs else "no_omitted",
            "stuck_time_group": tg,
            "stuck_waveform_40ns": wf,
            "role": role,
            "site_tester_channel": "TBD_BY_SITE_ENGINEER",
            "site_levels_vih_vil_voh_vol": "TBD_BY_SITE_ENGINEER",
        })

    # Write frozen_pin_manifest.csv & .json
    pin_csv = out_dir / "frozen_pin_manifest.csv"
    with pin_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(pin_rows[0].keys()))
        w.writeheader()
        w.writerows(pin_rows)
    (out_dir / "frozen_pin_manifest.json").write_text(
        json.dumps({"pin_count_stuck": 63, "pin_count_transition": 53, "omitted_in_transition": omitted_in_trans, "pins": pin_rows}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # Write waveform_and_clock_spec.json
    wf_spec = {
        "v93000_offline_compile_status": "NOT_RUN_PENDING_SITE_SMARTEST8",
        "hardware_validated": False,
        "stuck_at_nominal_timing": {
            "waveform_table": spt.EXPECTED_TSET,
            "period_ns": spt.EXPECTED_PERIOD_NS,
            "waveforms": spt.EXPECTED_WAVEFORMS,
            "symbol_semantics": {
                "0/1": "drive low/high (or return-to-zero pulse 20ns..30ns for input_time_gen_1)",
                "H/L": "active compare high/low at 10ns (output_time_gen_0 & _bidi_) or 29ns (output_time_gen_1 tdo_p)",
                "X": "masked (no compare; tester driver tri-stated Z on _bidi_)",
                "T": "unresolved tri-state/floating check (must NOT be treated as H/L; exits rc=3 in comparator)",
                "Z": "high-impedance drive/tri-state (encoded separately as Z_highz)",
            },
            "caution": "Nominal STIL relative event times are NOT hardware voltage levels or PCB/loadboard delay budgets.",
        },
        "transition_fast_clock_gate": {
            "ready_for_93k_conversion": False,
            "blockers": [
                "clk_i (10 ns) and jtag_tck_i (100 ns) are omitted from transition STIL and require explicit V93000 free-running/synchronized clock-source architecture (cannot simply share a single 40 ns digital period).",
                "jtag_tck_i (SoC debug JTAG) MUST NOT be conflated with tck_p (BSCAN/IJTAG TAP); jtag_tdo_o MUST NOT be conflated with tdo_p.",
                "DFT-006 ARCHIVED EXCERPTS VERIFIED: 3 single-pulse patterns (1240, 3117, 4388) on jtag_tck_i Edge#2 (+315 ns) are consistent with archived Tessent PatDB excerpts and 4735/4735 .0.vec post-shift bijection; do NOT add a 2nd pulse.",
            ],
        },
    }
    (out_dir / "waveform_and_clock_spec.json").write_text(json.dumps(wf_spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    samples = {}
    for profile, path in (("stuck_3", stil_3), ("stuck_64", stil_64), ("stuck_full", stil_full_stuck)):
        report = reports[profile]
        counts = report["counts"]
        sample = {"stil_path": str(path), "stil_sha256": report["input_sha256"],
                  "data_patterns": counts["data_patterns"], "tester_cycles": counts["tester_cycles"],
                  "counts": counts, "anchors_unused4_o": report["anchors"]}
        if profile in refs:
            sample["gate_replay_evidence"] = evidence[profile]
            sample["dft005_source_refs"] = refs[profile]
        samples[profile] = sample
    sample_manifest = {
        "v93000_offline_compile_status": "NOT_RUN_PENDING_SITE_SMARTEST8",
        "hardware_validated": False,
        "mainline_gate_netlist": {"path": str(vg_main), "sha256": sha256_file(vg_main)},
        "recommended_bringup_order": ["stuck_3", "stuck_64"],
        "samples": samples, "required_pin_scope": "all_63", "postshift": pulse,
        "verified_baseline_files": hashes, "mainline_synth": timing,
        "four_layer_acceptance_matrix": {
            "layer1_functional_and_dft_simulation": "ARCHIVED_BASELINE_CHECKED; see gate_replay_evidence",
            "layer2_static_timing_and_physical_signoff": "OPEN_NOT_CONVERGED; second-round baseline only",
            "layer3_v93000_conversion_and_smartest8_offline_compile": "PENDING_REAL_CONVERTER",
            "layer4_hardware_poweron_and_silicon_test": "NOT_RUN",
        },
    }
    (out_dir / "sample_manifest.json").write_text(json.dumps(sample_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Write site_intake_checklist.md
    checklist = """# Advantest V93000 / SmarTest 8 离线接入交接清单（DFT-008 预备包）

> **重要声明**：本预备包仅含源端锁定向量清单、引脚/波形规范与离线逐拍比对接口。**尚未执行 SmarTest 8 转换与离线编译，无实体芯片，严禁将本包内的 STIL 相对时刻当作硬件上电电平或板级时序预算。**

## 1. 四层独立验收当前状态

| 验收层 | 当前状态 | 依据 / 缺口 |
|---|---|---|
| 1. 功能与 DFT 门级仿真 | **已有主线证据通过** | 12 份主流程 transcript 零错；64 条固定样本 `serial.rc=0`（`OCC_MONITOR_PASSED`，慢捕获 62/2）；3 条样本保留 `replay.rc=1`（3/0） |
| 2. 静态时序与物理签核 | **未收敛（OPEN）** | 综合主时钟 `-576.31 ns`（典型库+500k 线负载）；缺 37 输入 / 40 输出板级预算；ECO 重评另有独立归档，不与主线混用 |
| 3. 93K 向量转换与 SmarTest 8 离线编译 | **未运行（待现场资源）** | 源端 3 条 / 64 条参考表及 `cycle_compare.py` 已就绪；缺授权 SmarTest 8 环境与转换器导出表 |
| 4. 真实硬件与硅片测试 | **未开展（无实体芯片）** | 无对应版次硅片/负载板，且无硬件上电授权 |

## 2. 需现场 V93000 工程师确认的输入项（全项待填，未臆造）

1. **SmarTest 8 环境与许可**：站点 SmarTest 8 精确版本、可用 STIL 导入/转换工具及许可模块、支持的 STIL 1.0 语法子集（是否原生支持 `Macro "scan_edt_grp1"` + `Shift` + `\\rN C` 重复写法 + `_bidi_` 双向切换）。
2. **引脚与板卡映射**：数字板卡型号，为 `frozen_pin_manifest.csv` 中 63 根引脚（先 3 条/64 条固定故障）填入 `site_tester_channel`（禁止混淆 `jtag_tck_i` 与 `tck_p`、`jtag_tdo_o` 与 `tdo_p`）。
3. **安全电平与上电序列**：器件供电轨、安全 `VIH/VIL/VOH/VOL/VT` 限值、复位顺序、是否允许先用回环板核对波形（回环通过仅证机台输出波形，不代表 Croc 硅片通过）。
4. **负载板延时预算**：32 根 `gpio0_io..31_io` 与 8 根常规外部输出的实际板级延时预算（供 DFT-007 `board_io_budget_template.tcl` 回填）。

## 3. 两个样本分别做 63 脚比对

先 stuck_3，再 stuck_64。输入和哈希见 sample_manifest.json。源端元数据中的 ref_file 须指向可用的原始 STIL，搬迁时仅调整路径并复核指纹。工具在比对前会从 STIL 重建源表。单脚、12 脚和 49 脚只用于诊断。真实转换数据需要留存站点版本、命令、编译日志和原始导出文件。

目标 meta.json 必须声明 schema_version=croc-dft005-v1、data_origin=target_converter_export、is_synthetic=false、profile、derived_from_source_ref_sha256（源 STIL）、csv_sha256（目标文件）、pins、pin_count。canonical_csv 格式填写 format、total_cycles 和 total_rows。rle_target_csv 填写 format、compressed_vectors 和 expanded_cycles。必须填写 ref_file（可读的转换器原始导出路径）和 ref_sha256，程序将重新核对其摘要。

在检查器目录运行，将路径改为实际输入，64 条时同步替换四个输入路径及输出名。

    python -B -X utf8 cycle_compare.py compare --source-csv src_stuck_3_all_63.csv --source-meta src_stuck_3_all_63.meta.json --target-csv target3.csv --target-meta target3.meta.json --json-out compare3.json

3 条 4428 拍 / 278964 行，64 条 10772 拍 / 678636 行（展开后）。两次均要求 rc=0、all_63_checked=true、diagnostic_only=false、summary.total_diffs=0、summary.unresolved_count=0。逐拍一致只说明两张表在已定义字段上一致，需另外核实转换器来源、编译和板级参数。

过渡向量仍待 10 ns / 100 ns 时钟发生与同步方案。三条单沿见 postshift，勿补脉冲。
"""
    (out_dir / "site_intake_checklist.md").write_text(checklist, encoding="utf-8")

    # Write bundle SHA-256 index
    bundle_files = sorted(p for p in out_dir.iterdir() if p.is_file() and p.name != "BUNDLE_SHA256.txt")
    lines = [f"{sha256_file(p)}  {p.name}" for p in bundle_files]
    (out_dir / "BUNDLE_SHA256.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    return len(bundle_files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pkg-root", type=Path)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    out = args.out_dir.resolve()
    try:
        root = package_root(args.pkg_root)
        if out.exists() and any(out.iterdir()):
            raise ValueError("choose a new --out-dir to preserve prior evidence")
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out.parent) as staging:
            bundle = Path(staging) / "bundle"
            bundle.mkdir()
            count = build(root, bundle)
            if out.exists():
                out.rmdir()
            bundle.rename(out)
    except (OSError, ValueError, KeyError, IndexError, spt.StilError) as exc:
        print(f"PREP_FAILED: {exc}", file=sys.stderr)
        return 1
    print(f"DFT-008 PREP BUNDLE READY (OFFLINE PRE-CONVERSION ONLY): {count} files in {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
