#!/usr/bin/env python3
"""Strict converter & independent verifier: Tessent stuck-at STIL -> SmarTest 8.7.4.1 .pat ZIP.

Supports locked Croc SoC Example 1 profiles (stuck_3, stuck_64, stuck_full) as well as custom
stuck-at STIL slices (e.g. postscan_opt_s2 / TPI trials) with strict anti-truncation guardrails.

Matches the native SmarTest 8.7.4.1 .pat ZIP archive schema:
  - Program.sprg        (XML with comma-separated <Instrument id="..."> and <Instruction id="genVec" value="N"/>)
  - Vectors.vec         (N lines x 63 ASCII chars + LF '\\n', exact pin order)
  - Comments.cmt        (empty text file)
  - PatternComment.txt  (human-readable provenance & safety banner)

Usage:
  python stil_to_smt8_pat.py <in.stil> <out.pat> [--profile {auto,stuck_3,stuck_64,stuck_full,custom}]
                             [--expected-patterns N] [--trace-csv <trace.csv>]
                             [--report-json <out.json>] [--run-neg-tests]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter

TSET = "tset_gen_tp1"
MACRO_NAME = "scan_edt_grp1"
SCAN_LEN = 102
DEFAULT_CHAIN_PATTERNS = 37

LOCKED_PROFILES: dict[str, dict[str, object]] = {
    "stuck_3": {
        "stil_sha256": "c224be17bd1333fea0561f3cda4ccb8eac89758c795a94a865132dd742c64524",
        "nchain": 37,
        "npat": 3,
        "nvec": 186,
        "ncyc": 4428,
        "scan_len": 102,
        "nchannels": 3,
    },
    "stuck_64": {
        "stil_sha256": "33ec1dba6bf4f98ffd4a9cc3bcffa7c5194da04f5cf756b098a40596fba02c7f",
        "nchain": 37,
        "npat": 64,
        "nvec": 369,
        "ncyc": 10772,
        "scan_len": 102,
        "nchannels": 3,
    },
    "stuck_full": {
        "stil_sha256": "1b71799ebd183672f9e02bb9558d8e88b453b68d7b5da45546a16eb950677bf5",
        "nchain": 37,
        "npat": 1289,
        "nvec": 4213,
        "ncyc": 138341,
        "scan_len": 102,
        "nchannels": 3,
    },
    "opt7_stuck_full": {
        "stil_sha256": "2aa269e77c2722a5aa83703ed64037976d2efe8da5477507ddc745b0751e052d",
        "nchain": 37,
        "npat": 929,
        "nvec": 3104,
        "ncyc": 45696,
        "scan_len": 45,
        "nchannels": 6,
    },
    "opt7_reordered_stuck_full": {
        "stil_sha256": "1956513ee0c6bc180a45851c12a7e1e54268de839befbd3f95c8c58439b57e70",
        "nchain": 37,
        "npat": 957,
        "nvec": 3199,
        "ncyc": 47023,
        "scan_len": 45,
        "nchannels": 6,
    },
}

# Default 3x3 macro shift channel names -> real pin names (overridden dynamically when SignalGroups declares ScanIn/ScanOut)
SHIFT_MAP = {
    "_edt_croc_chip_rtl2_tessent_edt_c1_inst__edt_block_channel1_unused3_i_": "unused3_i",
    "_edt_croc_chip_rtl2_tessent_edt_c1_inst__edt_block_channel1_unused4_o_": "unused4_o",
    "_edt_croc_chip_rtl2_tessent_edt_c1_inst__edt_block_channel2_unused4_i_": "unused4_i",
    "_edt_croc_chip_rtl2_tessent_edt_c1_inst__edt_block_channel2_unused5_o_": "unused5_o",
    "_edt_croc_chip_rtl2_tessent_edt_c1_inst__edt_block_channel3_unused5_i_": "unused5_i",
    "_edt_croc_chip_rtl2_tessent_edt_c1_inst__edt_block_channel3_unused6_o_": "unused6_o",
}

RE_SCAN_GRP = re.compile(
    r'"([^"]+)"\s*=\s*\'\s*"([^"]+)"\s*\'\s*\{\s*(ScanIn|ScanOut)\s+(\d+)\s*;\s*\}'
)

VALID_INPUT_SYMS = set("01")
VALID_OUTPUT_SYMS = set("LHXT")
VALID_BIDI_SYMS = set("01ZLHXT")

RE_RLE = re.compile(r"\\r(\d+)\s+(\S)")
RE_W = re.compile(r'W\s+"?(\w+)"?\s*;')
RE_LBL = re.compile(r'"([^"]+)"\s*:')
RE_V = re.compile(r"V\s*\{")
RE_MAC = re.compile(r'Macro\s+"([^"]+)"\s*\{')
RE_ASSIGN = re.compile(r'("[^"]+"|\w+)\s*=\s*([^;]+);')
RE_ASSIGN_CLEAN = re.compile(r'("[^"]+"|\w+)\s*=\s*[^;]+;')
RE_MAC_ASSIGN = re.compile(r'"([^"]+)"\s*=\s*([^;]+);')
RE_MAC_ASSIGN_CLEAN = re.compile(r'"[^"]+"\s*=\s*[^;]+;')


def die(msg: str) -> None:
    raise SystemExit(f"ERROR: {msg}")


def match_brace(text: str, open_idx: int) -> int:
    depth = 0
    for k in range(open_idx, len(text)):
        c = text[k]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return k
    die("Unbalanced braces in STIL")
    raise AssertionError


def get_block(text: str, pattern: str, what: str) -> str:
    m = re.search(pattern, text)
    if not m:
        die(f"Missing block: {what}")
    open_idx = text.find("{", m.start(), m.end())
    if open_idx < 0:
        die(f"Missing '{{' for {what}")
    return text[open_idx + 1 : match_brace(text, open_idx)]


def strip_comments(raw: str) -> str:
    t = re.sub(r"Ann\s*\{\*.*?\*\}", "", raw, flags=re.S)
    t = re.sub(r"//[^\n]*", "", t)
    return t


def expand_rle(expr: str) -> list[str]:
    expr = expr.strip()
    out: list[str] = []
    pos = 0
    n = len(expr)
    while pos < n:
        if expr[pos].isspace():
            pos += 1
            continue
        m = RE_RLE.match(expr, pos)
        if m:
            cnt = int(m.group(1))
            if cnt <= 0:
                die(f"Invalid repeat count in {expr!r}")
            out.extend([m.group(2)] * cnt)
            pos = m.end()
        else:
            ch = expr[pos]
            if ch in "\\;{}":
                die(f"Unexpected token {ch!r} in waveform expression {expr!r}")
            out.append(ch)
            pos += 1
    return out


def resolve_profile(profile: str, stil_sha: str) -> str:
    if profile == "auto":
        for name, spec in LOCKED_PROFILES.items():
            if spec["stil_sha256"] == stil_sha:
                return name
        return "custom"
    if profile in LOCKED_PROFILES or profile == "custom":
        return profile
    die(f"Unknown profile: {profile!r}")
    raise AssertionError


def parse_stil(
    stil_path: str,
    profile: str = "auto",
    expected_patterns: int | None = None,
    expected_chains: int = DEFAULT_CHAIN_PATTERNS,
) -> dict:
    raw_bytes = Path(stil_path).read_bytes()
    stil_sha = hashlib.sha256(raw_bytes).hexdigest()
    raw = raw_bytes.decode("utf-8")

    resolved_profile = resolve_profile(profile, stil_sha)

    tc = re.search(r"Total count\s+Patterns:(\d+)\s+Vectors:(\d+)\s+TesterCycles:(\d+)", raw)
    if not tc:
        die("Missing 'Total count Patterns:... Vectors:... TesterCycles:...' annotation")
    npat, nvec, ncyc = map(int, tc.groups())
    if npat <= 0:
        die(f"Invalid pattern count in header: {npat}")

    if resolved_profile in LOCKED_PROFILES:
        spec = LOCKED_PROFILES[resolved_profile]
        if stil_sha != spec["stil_sha256"]:
            die(
                f"SHA-256 mismatch for locked profile {resolved_profile}: "
                f"got {stil_sha}, expected {spec['stil_sha256']}"
            )
        if (expected_chains, npat, nvec, ncyc) != (spec["nchain"], spec["npat"], spec["nvec"], spec["ncyc"]):
            die(
                f"Header count mismatch for locked profile {resolved_profile}: "
                f"got ({expected_chains},{npat},{nvec},{ncyc}), expected "
                f"({spec['nchain']},{spec['npat']},{spec['nvec']},{spec['ncyc']})"
            )

    if expected_patterns is not None and npat != expected_patterns:
        die(f"Pattern count mismatch against --expected-patterns: header={npat}, expected={expected_patterns}")

    expected_labels = [f"chain_pattern {i}" for i in range(expected_chains)] + [
        f"pattern {i}" for i in range(npat)
    ]

    txt = strip_comments(raw)

    # 1. Signals (preserve exact order & direction)
    sig_blk = get_block(txt, r"\bSignals\s*\{", "Signals")
    signals: list[str] = []
    sig_dir: dict[str, str] = {}
    for m in re.finditer(r'"([^"]+)"\s+(In|Out|InOut)\s*;', sig_blk):
        name, direction = m.group(1), m.group(2)
        if name in sig_dir:
            die(f"Duplicate signal {name}")
        signals.append(name)
        sig_dir[name] = direction
    if len(signals) != 63:
        die(f"Expected 63 signals in stuck STIL, got {len(signals)}")

    # 2. SignalGroups (_pi_, _po_, _bidi_)
    sg_blk = get_block(txt, r"\bSignalGroups\s*\{", "SignalGroups")
    groups: dict[str, list[str]] = {}
    for m in re.finditer(
        r'\b(_pi_|_po_|_bidi_|input_time_gen_0|input_time_gen_1|output_time_gen_0|output_time_gen_1)\s*=\s*\'([^\']+)\'\s*;',
        sg_blk,
    ):
        gname = m.group(1)
        members = re.findall(r'"([^"]+)"', m.group(2))
        groups[gname] = members
    for req in ("_pi_", "_po_", "_bidi_", "input_time_gen_0", "input_time_gen_1", "output_time_gen_0", "output_time_gen_1"):
        if req not in groups:
            die(f"Missing SignalGroup {req}")
    if len(groups["_pi_"]) != 19 or len(groups["_po_"]) != 12 or len(groups["_bidi_"]) != 32:
        die(f"Unexpected group widths: pi={len(groups['_pi_'])}, po={len(groups['_po_'])}, bidi={len(groups['_bidi_'])}")

    # Dynamically extract EDT scan channel mapping & ScanLength from SignalGroups (supports both 3x3 and 6x6!)
    shift_map: dict[str, str] = {}
    scan_lens: set[int] = set()
    for m in RE_SCAN_GRP.finditer(sg_blk):
        grp_name, pin_name, kind, slen_s = m.groups()
        if pin_name not in sig_dir:
            die(f"Scan group {grp_name} references unknown signal {pin_name}")
        shift_map[grp_name] = pin_name
        scan_lens.add(int(slen_s))
    if shift_map:
        if len(scan_lens) != 1:
            die(f"Inconsistent ScanLength values across EDT channels: {scan_lens}")
        scan_len = next(iter(scan_lens))
    else:
        shift_map = dict(SHIFT_MAP)
        scan_len = SCAN_LEN

    if resolved_profile in LOCKED_PROFILES:
        spec = LOCKED_PROFILES[resolved_profile]
        if scan_len != spec["scan_len"] or len(shift_map) != 2 * int(spec["nchannels"]):
            die(
                f"EDT geometry mismatch for locked profile {resolved_profile}: "
                f"scan_len={scan_len} (expected {spec['scan_len']}), "
                f"shift_pins={len(shift_map)} (expected {2 * int(spec['nchannels'])})"
            )

    # 3. Verify WaveformTable tset_gen_tp1
    wt_names = set(re.findall(r'WaveformTable\s+"?(\w+)"?\s*\{', txt))
    if wt_names != {TSET}:
        die(f"Unexpected WaveformTables: {wt_names}")
    wb = get_block(txt, rf'WaveformTable\s+"?{TSET}"?\s*\{{', f"WaveformTable {TSET}")
    if not re.search(r"Period\s+'40ns'\s*;", wb):
        die("Expected Period '40ns'")
    wf_blk = get_block(wb, r"\bWaveforms\s*\{", "Waveforms")
    out0_blk = get_block(wf_blk, r"\boutput_time_gen_0\s*\{", "output_time_gen_0")
    if not re.search(r"LHXT\s*\{\s*'10ns'\s+L/H/X/T\s*;\s*\}", out0_blk):
        die("output_time_gen_0 waveform changed")
    out1_blk = get_block(wf_blk, r"\boutput_time_gen_1\s*\{", "output_time_gen_1")
    if not re.search(r"LHXT\s*\{\s*'29ns'\s+L/H/X/T\s*;\s*\}", out1_blk):
        die("output_time_gen_1 waveform changed")
    if "tck_p" not in sig_dir or "unused2_i" not in sig_dir:
        die("Missing clock pin tck_p or unused2_i")

    # 4. Expand Pattern scan_test sequentially (strict parser)
    pat_blk = get_block(txt, r'\bPattern\s+"?scan_test"?\s*\{', "Pattern scan_test")
    pos = 0
    n = len(pat_blk)
    state: dict[str, str] = {}
    cycles: list[str] = []
    labels_seen: list[str] = []
    v_count = 0
    macro_count = 0
    last_op = ""

    def emit_current_state(src_tag: str) -> None:
        if len(state) != len(signals):
            missing = [s for s in signals if s not in state]
            die(f"Incomplete pin state at cycle {len(cycles)} ({src_tag}): missing {missing[:5]}")
        row = []
        for s in signals:
            ch = state[s]
            d = sig_dir[s]
            if d == "In" and ch not in VALID_INPUT_SYMS:
                die(f"Invalid input char {ch!r} on {s} at cycle {len(cycles)}")
            if d == "Out" and ch not in VALID_OUTPUT_SYMS:
                die(f"Invalid output char {ch!r} on {s} at cycle {len(cycles)}")
            if d == "InOut" and ch not in VALID_BIDI_SYMS:
                die(f"Invalid bidi char {ch!r} on {s} at cycle {len(cycles)}")
            row.append(ch)
        cycles.append("".join(row))

    while pos < n:
        while pos < n and pat_blk[pos].isspace():
            pos += 1
        if pos >= n:
            break

        # W statement
        m_w = RE_W.match(pat_blk, pos)
        if m_w:
            if m_w.group(1) != TSET:
                die(f"Unsupported WaveformTable {m_w.group(1)!r}")
            pos = m_w.end()
            continue

        # Label "chain_pattern N": or "pattern N":
        m_lbl = RE_LBL.match(pat_blk, pos)
        if m_lbl:
            labels_seen.append(m_lbl.group(1))
            pos = m_lbl.end()
            continue

        # V { ... }
        m_v = RE_V.match(pat_blk, pos)
        if m_v:
            open_idx = m_v.end() - 1
            close_idx = match_brace(pat_blk, open_idx)
            body = pat_blk[open_idx + 1 : close_idx]
            for am in RE_ASSIGN.finditer(body):
                lhs = am.group(1).strip('"')
                vals = expand_rle(am.group(2))
                if lhs in groups:
                    members = groups[lhs]
                    if len(vals) != len(members):
                        die(f"Width mismatch for {lhs} at cycle {len(cycles)}: got {len(vals)}, expected {len(members)}")
                    for m_sig, ch in zip(members, vals):
                        state[m_sig] = ch
                elif lhs in sig_dir:
                    if len(vals) != 1:
                        die(f"Width mismatch for {lhs} at cycle {len(cycles)}: got {len(vals)}, expected 1")
                    state[lhs] = vals[0]
                else:
                    die(f"Unknown LHS {lhs!r} in V block at cycle {len(cycles)}")
            rem = RE_ASSIGN_CLEAN.sub("", body).strip()
            if rem:
                die(f"Unparsed token in V block at cycle {len(cycles)}: {rem!r}")
            emit_current_state("V")
            v_count += 1
            last_op = "V"
            pos = close_idx + 1
            continue

        # Macro "scan_edt_grp1" { ... }
        m_mac = RE_MAC.match(pat_blk, pos)
        if m_mac:
            mname = m_mac.group(1)
            if mname != MACRO_NAME:
                die(f"Unsupported Macro {mname!r}")
            open_idx = m_mac.end() - 1
            close_idx = match_brace(pat_blk, open_idx)
            body = pat_blk[open_idx + 1 : close_idx]
            shift_data: dict[str, list[str]] = {}
            for am in RE_MAC_ASSIGN.finditer(body):
                lhs = am.group(1)
                if lhs not in shift_map:
                    die(f"Unexpected Macro argument {lhs!r}")
                vals = expand_rle(am.group(2))
                if len(vals) != scan_len:
                    die(f"Macro width mismatch on {lhs}: got {len(vals)}, expected {scan_len}")
                shift_data[shift_map[lhs]] = vals
            if set(shift_data.keys()) != set(shift_map.values()):
                die(f"Macro missing channels: {set(shift_map.values()) - set(shift_data.keys())}")
            rem = RE_MAC_ASSIGN_CLEAN.sub("", body).strip()
            if rem:
                die(f"Unparsed token in Macro block: {rem!r}")
            for bit in range(scan_len):
                state["unused0_i"] = "1"
                state["unused1_i"] = "0"
                state["unused2_i"] = "1"
                for pin_name, seq in shift_data.items():
                    state[pin_name] = seq[bit]
                emit_current_state(f"Macro[{bit}]")
            macro_count += 1
            last_op = "Macro"
            pos = close_idx + 1
            continue

        die(f"Unsupported statement in Pattern scan_test at offset {pos}: {pat_blk[pos:pos+60]!r}")

    # Strict global integrity checks (anti-truncation & recounting guardrails)
    if labels_seen != expected_labels:
        die(
            f"Label sequence mismatch: seen={len(labels_seen)} (first_bad or tail={labels_seen[-3:]}), "
            f"expected={len(expected_labels)} ({expected_labels[-3:]})"
        )
    if last_op != "Macro":
        die("Missing trailing final unload Macro (MISSING_FINAL_CAPTURE_OR_UNLOAD)")
    if macro_count < expected_chains + npat + 1:
        die(
            f"Insufficient scan shift Macros: got {macro_count}, "
            f"expected >= {expected_chains + npat + 1} (load + unload)"
        )
    calc_vec = v_count + macro_count
    calc_cyc = v_count + scan_len * macro_count
    if calc_vec != nvec or calc_cyc != ncyc or len(cycles) != ncyc:
        die(
            f"Count mismatch: v={v_count}, macro={macro_count}, "
            f"calc_vec={calc_vec}/{nvec}, calc_cyc={calc_cyc}/{ncyc}, expanded={len(cycles)}"
        )

    return {
        "profile": resolved_profile,
        "stil_sha256": stil_sha,
        "signals": signals,
        "sig_dir": sig_dir,
        "cycles": cycles,
        "scan_len": scan_len,
        "shift_channels": len(shift_map) // 2,
        "nchain": expected_chains,
        "npat": npat,
        "nvec": nvec,
        "ncyc": ncyc,
        "v_count": v_count,
        "macro_count": macro_count,
        "labels": labels_seen,
    }


def write_smt8_pat(parsed: dict, out_pat: str) -> str:
    os.makedirs(os.path.dirname(os.path.abspath(out_pat)), exist_ok=True)
    signals: list[str] = parsed["signals"]
    cycles: list[str] = parsed["cycles"]
    ncyc = len(cycles)
    npat = parsed["npat"]
    nchain = parsed["nchain"]
    inst_id = ",".join(signals)

    tag = parsed["profile"] if parsed["profile"] != "custom" else f"stuck_{npat}"
    program_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<Program xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="Program.xsd">\n'
        f'  <Instrument id="{inst_id}">\n'
        f'    <Instruction id="genVec" value="{ncyc}"/>\n'
        '  </Instrument>\n'
        '</Program>\n'
    )
    vectors_txt = "".join(row + "\n" for row in cycles)
    comments_txt = ""
    pat_comment = (
        f"Croc SoC Example 1 - {tag} STIL -> SmarTest 8.7.4.1 Native .pat\n"
        f"Source STIL SHA-256: {parsed['stil_sha256']}\n"
        f"Scope: {nchain} chain patterns + {npat} data patterns (0..{npat - 1}), "
        f"{parsed['nvec']} Vectors, {ncyc} TesterCycles, {len(signals)} pins, Period=40ns\n"
        "NOTICE: Generated offline from Tessent STIL matching SmarTest 8.7.4.1 Functional.pat ZIP schema.\n"
        "NOT validated on physical Croc silicon.\n"
    )

    with zipfile.ZipFile(out_pat, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in [
            ("Program.sprg", program_xml.encode("utf-8")),
            ("Vectors.vec", vectors_txt.encode("ascii")),
            ("Comments.cmt", comments_txt.encode("utf-8")),
            ("PatternComment.txt", pat_comment.encode("utf-8")),
        ]:
            zi = zipfile.ZipInfo(name, date_time=(2026, 12, 24, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(zi, data)

    return hashlib.sha256(Path(out_pat).read_bytes()).hexdigest()


def verify_pat_roundtrip(pat_path: str, ref_parsed: dict, trace_csv: str | None = None) -> dict:
    """Independently re-read .pat ZIP from disk and verify every single cycle & pin symbol."""
    with zipfile.ZipFile(pat_path, "r") as zf:
        names = zf.namelist()
        if names != ["Program.sprg", "Vectors.vec", "Comments.cmt", "PatternComment.txt"]:
            raise ValueError(f"Unexpected ZIP entries: {names}")
        prog_xml = zf.read("Program.sprg").decode("utf-8")
        vec_raw = zf.read("Vectors.vec")

    root = ET.fromstring(prog_xml)
    inst = root.find("Instrument")
    if inst is None:
        raise ValueError("Missing <Instrument> in Program.sprg")
    pat_signals = inst.attrib["id"].split(",")
    instr = inst.find("Instruction")
    if instr is None or instr.attrib.get("id") != "genVec":
        raise ValueError("Missing genVec Instruction in Program.sprg")
    gen_vec = int(instr.attrib["value"])

    if b"\r" in vec_raw:
        raise ValueError("Vectors.vec contains CR bytes (must be LF only)")
    vec_lines = vec_raw.decode("ascii").split("\n")
    if vec_lines[-1] != "":
        raise ValueError("Vectors.vec must end with trailing LF")
    vec_lines = vec_lines[:-1]

    if pat_signals != ref_parsed["signals"]:
        raise ValueError("Signal list/order mismatch between .pat and STIL")
    if gen_vec != len(vec_lines) or len(vec_lines) != len(ref_parsed["cycles"]):
        raise ValueError(
            f"Cycle count mismatch: genVec={gen_vec}, lines={len(vec_lines)}, ref={len(ref_parsed['cycles'])}"
        )

    diffs = 0
    first_diff = None
    width = len(pat_signals)
    for c_idx, (got, exp) in enumerate(zip(vec_lines, ref_parsed["cycles"])):
        if len(got) != width:
            raise ValueError(f"Line width mismatch at cycle {c_idx}: {len(got)} != {width}")
        if got != exp:
            for p_idx, (gc, ec) in enumerate(zip(got, exp)):
                if gc != ec:
                    diffs += 1
                    if first_diff is None:
                        first_diff = {"cycle": c_idx, "pin": pat_signals[p_idx], "got": gc, "expected": ec}

    u4_idx = pat_signals.index("unused4_o")
    u4_counts = Counter(row[u4_idx] for row in vec_lines)
    u4_active = [(i, row[u4_idx]) for i, row in enumerate(vec_lines) if row[u4_idx] in ("H", "L")]
    trace_checked = 0
    trace_diffs = 0
    if trace_csv and os.path.isfile(trace_csv):
        with open(trace_csv, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                c0 = int(row["cycle0"])
                exp_sym = row["symbol"]
                got_sym = vec_lines[c0][u4_idx]
                trace_checked += 1
                if got_sym != exp_sym:
                    trace_diffs += 1
                    if first_diff is None:
                        first_diff = {
                            "cycle": c0,
                            "pin": "unused4_o",
                            "got": got_sym,
                            "expected": exp_sym,
                            "source": "trace.csv",
                        }

    all_syms = Counter(ch for row in vec_lines for ch in row)

    return {
        "entries": names,
        "genVec": gen_vec,
        "pins": width,
        "total_symbols": gen_vec * width,
        "diffs": diffs,
        "first_diff": first_diff,
        "unused4_o_counts": dict(u4_counts),
        "unused4_o_first_compare": {"cycle0": u4_active[0][0], "sym": u4_active[0][1]} if u4_active else None,
        "unused4_o_last_compare": {"cycle0": u4_active[-1][0], "sym": u4_active[-1][1]} if u4_active else None,
        "trace_csv_checked": trace_checked,
        "trace_csv_diffs": trace_diffs,
        "all_symbol_counts": dict(sorted(all_syms.items())),
    }


def run_negative_tests(in_stil: str, pat_path: str, ref_parsed: dict, tmp_dir: str) -> list[dict]:
    """Prove converter & verifier catch 5 corruption classes across any stuck-at profile."""
    os.makedirs(tmp_dir, exist_ok=True)
    with zipfile.ZipFile(pat_path, "r") as zf:
        base_files = {n: zf.read(n) for n in zf.namelist()}

    u4_idx = ref_parsed["signals"].index("unused4_o")
    base_lines = base_files["Vectors.vec"].decode("ascii").splitlines()
    ncyc = ref_parsed["ncyc"]
    scan_len = int(ref_parsed.get("scan_len", SCAN_LEN))
    assert len(base_lines) == ncyc and ncyc > scan_len + 10

    def write_mut(tag: str, sprg: bytes, vecs: list[str]) -> str:
        mp = os.path.join(tmp_dir, f"mut_{tag}.pat")
        with zipfile.ZipFile(mp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("Program.sprg", sprg)
            zf.writestr("Vectors.vec", ("\n".join(vecs) + "\n").encode("ascii"))
            zf.writestr("Comments.cmt", base_files["Comments.cmt"])
            zf.writestr("PatternComment.txt", base_files["PatternComment.txt"])
        return mp

    results: list[dict] = []

    # 1. Flip first active H/L compare on unused4_o
    cmp_cycle, cmp_sym = next((i, row[u4_idx]) for i, row in enumerate(base_lines) if row[u4_idx] in ("H", "L"))
    flipped_sym = "H" if cmp_sym == "L" else "L"
    m1 = list(base_lines)
    row = list(m1[cmp_cycle])
    row[u4_idx] = flipped_sym
    m1[cmp_cycle] = "".join(row)
    mp1 = write_mut("flip_hl", base_files["Program.sprg"], m1)
    r1 = verify_pat_roundtrip(mp1, ref_parsed)
    ok1 = r1["diffs"] == 1 and r1["first_diff"] == {
        "cycle": cmp_cycle,
        "pin": "unused4_o",
        "got": flipped_sym,
        "expected": cmp_sym,
    }
    results.append({"test": f"flip_hl_cycle{cmp_cycle}_unused4_o", "caught": ok1, "detail": r1["first_diff"]})

    # 2. Mask X leaked to active compare L on unused4_o
    x_cycle = next(i for i, row in enumerate(base_lines) if row[u4_idx] == "X")
    m2 = list(base_lines)
    row = list(m2[x_cycle])
    row[u4_idx] = "L"
    m2[x_cycle] = "".join(row)
    mp2 = write_mut("x_leak", base_files["Program.sprg"], m2)
    r2 = verify_pat_roundtrip(mp2, ref_parsed)
    ok2 = r2["diffs"] == 1 and r2["first_diff"] == {
        "cycle": x_cycle,
        "pin": "unused4_o",
        "got": "L",
        "expected": "X",
    }
    results.append({"test": f"mask_x_leak_cycle{x_cycle}_unused4_o", "caught": ok2, "detail": r2["first_diff"]})

    # 3. Truncate final unload macro (ncyc -> ncyc - scan_len) AND update genVec to match (stealth .pat truncation!)
    m3 = base_lines[:-scan_len]
    sprg3 = base_files["Program.sprg"].replace(
        f'value="{ncyc}"'.encode("ascii"),
        f'value="{ncyc - scan_len}"'.encode("ascii"),
    )
    mp3 = write_mut("truncate_tail", sprg3, m3)
    try:
        verify_pat_roundtrip(mp3, ref_parsed)
        results.append({"test": f"stealth_truncate_tail_{scan_len}_pat", "caught": False, "detail": "MISSED"})
    except ValueError as exc:
        results.append({"test": f"stealth_truncate_tail_{scan_len}_pat", "caught": True, "detail": str(exc)})

    # 4. Shift all vectors by 1 cycle
    m4 = base_lines[1:] + [base_lines[0]]
    mp4 = write_mut("shift_1cyc", base_files["Program.sprg"], m4)
    r4 = verify_pat_roundtrip(mp4, ref_parsed)
    ok4 = r4["diffs"] >= 10
    results.append({"test": "shift_by_1_cycle", "caught": ok4, "detail": f"diffs={r4['diffs']}, first={r4['first_diff']}"})

    # 5. Stealth STIL-level truncation: drop trailing Macro AND rewrite Total count annotation
    raw_stil = Path(in_stil).read_text(encoding="utf-8")
    last_macro_idx = raw_stil.rfind(f'Macro "{MACRO_NAME}"')
    close_idx = match_brace(raw_stil, raw_stil.find("{", last_macro_idx))
    mut_stil = raw_stil[:last_macro_idx] + raw_stil[close_idx + 1 :]
    mut_stil = re.sub(
        r"Total count\s+Patterns:(\d+)\s+Vectors:(\d+)\s+TesterCycles:(\d+)",
        f"Total count Patterns:{ref_parsed['npat']} Vectors:{ref_parsed['nvec'] - 1} TesterCycles:{ncyc - scan_len}",
        mut_stil,
    )
    mut_stil_path = os.path.join(tmp_dir, "mut_truncated_recounted.stil")
    with open(mut_stil_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(mut_stil)
    try:
        parse_stil(mut_stil_path, profile="custom", expected_patterns=ref_parsed["npat"])
        results.append({"test": "stealth_stil_truncated_recounted", "caught": False, "detail": "MISSED"})
    except SystemExit as exc:
        results.append({"test": "stealth_stil_truncated_recounted", "caught": True, "detail": str(exc)})

    for fn in ("mut_flip_hl.pat", "mut_x_leak.pat", "mut_truncate_tail.pat", "mut_shift_1cyc.pat", "mut_truncated_recounted.stil"):
        fp = os.path.join(tmp_dir, fn)
        if os.path.isfile(fp):
            os.remove(fp)

    return results


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("in_stil")
    ap.add_argument("out_pat")
    ap.add_argument(
        "--profile",
        default="auto",
        choices=["auto", "stuck_3", "stuck_64", "stuck_full", "opt7_stuck_full", "opt7_reordered_stuck_full", "custom"],
    )
    ap.add_argument("--expected-patterns", type=int, default=None)
    ap.add_argument("--trace-csv", default=None)
    ap.add_argument("--report-json", default=None)
    ap.add_argument("--run-neg-tests", action="store_true")
    args = ap.parse_args()

    parsed = parse_stil(args.in_stil, profile=args.profile, expected_patterns=args.expected_patterns)
    pat_sha = write_smt8_pat(parsed, args.out_pat)
    ver = verify_pat_roundtrip(args.out_pat, parsed, args.trace_csv)

    if ver["diffs"] != 0 or ver["trace_csv_diffs"] != 0:
        die(f"Round-trip verification FAILED: {ver}")

    neg = []
    if args.run_neg_tests:
        with tempfile.TemporaryDirectory(prefix="pat_neg_") as tmp_dir:
            neg = run_negative_tests(args.in_stil, args.out_pat, parsed, tmp_dir)
        if not all(r["caught"] for r in neg):
            die(f"Negative test FAILED: {neg}")

    report = {
        "profile": parsed["profile"],
        "source_stil": os.path.abspath(args.in_stil),
        "source_stil_sha256": parsed["stil_sha256"],
        "output_pat": os.path.abspath(args.out_pat),
        "output_pat_bytes": os.path.getsize(args.out_pat),
        "output_pat_sha256": pat_sha,
        "chain_patterns": parsed["nchain"],
        "data_patterns": parsed["npat"],
        "v_count": parsed["v_count"],
        "macro_count": parsed["macro_count"],
        "vectors": parsed["nvec"],
        "tester_cycles": parsed["ncyc"],
        "verification": ver,
        "negative_tests": neg,
    }
    if args.report_json:
        os.makedirs(os.path.dirname(os.path.abspath(args.report_json)), exist_ok=True)
        with open(args.report_json, "w", encoding="utf-8", newline="\n") as f:
            json.dump(report, f, indent=2)

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
