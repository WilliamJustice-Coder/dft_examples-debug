"""绑定冻结的第二轮网表、原始日志与两组切片。"""
from pathlib import Path
import hashlib
import json
import re

from croc_evidence_root import REG_REL

EXAMPLE = "1.croc_soc_mbist_edt_flat"


def sha(path):
    with path.open("rb") as f:
        h = hashlib.sha256()
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
        return h.hexdigest()


def require(value, reason):
    if not value:
        raise ValueError(reason)


def verify_files(root):
    manifest = Path(__file__).with_name("croc_baseline_files.json")
    hashes = json.loads(manifest.read_text(encoding="utf-8"))
    for name, expected in hashes.items():
        path = root / name
        require(path.is_file() and sha(path) == expected, f"missing or altered baseline artifact: {name}")
    return hashes


def text(path):
    return path.read_text(encoding="utf-8", errors="replace")


def verify_replays(root):
    reg = root / REG_REL
    design = reg / EXAMPLE
    transcripts = sorted(design.rglob("transcript"))
    require(len(transcripts) == 12, "expected 12 signoff transcripts")
    for path in transcripts:
        data = text(path)
        require(re.search(r"Number of miscompares += +0\s", data) and "Errors: 0," in data
                and not re.search(r"Errors: +[1-9]|miscompares += +[1-9]|\*\* (Error|Fatal):", data), path)
    atpg = text(design / "flow_logs/step5c.log")
    passed = "No error between simulated and expected patterns"
    require(atpg.count(passed) == 4 and "SIM_CHECK: ALL PASSED" in atpg
            and not re.search(r"Errors: +[1-9]|Mismatch at ", atpg), "ATPG replay evidence")
    for tag in ("verify", "flow"):
        require(text(reg / (tag + ".rc")).strip() == "0", tag)
    result = {}
    for profile, idx, stage, slow, expected_rc in (
        ("stuck_3", "01", "replay", [3, 0], 1),
        ("stuck_64", "02", "serial", [62, 2], 0),
    ):
        folder = root / "xiazai/dft_examples_pr/DFT工程/证据/regression_2018" / ("dft93k_" + idx)
        log = folder / (stage + ".log")
        data = text(log)
        rc = int(text(folder / (stage + ".rc")).strip())
        pulses = [int(x) for x in re.findall(r"OCC_RESULT [^\n]*slow=(\d+)", data)]
        errors = [int(x) for x in re.findall(r"Errors:\s*(\d+)", data)]
        require(errors and max(errors) == 0 and passed in data and rc == expected_rc and pulses == slow
                and "conflict=0 unknown=0 bad_disable=0" in data
                and (idx == "01" or "OCC_MONITOR_PASSED" in data), log)
        result[profile] = {"source": log.relative_to(root).as_posix(), "questa_errors": max(errors),
                           "occ_slow_captures": pulses, "replay_rc": rc, "dual_domain_pass": rc == 0}
    return result


def verify_postshift(reg, evidence):
    """四个 PatDB 摘录与原始监测值交叉检查，末次卸载单列。"""
    pc = reg / "pulse_check"
    pulse = text(pc / "pulses.tsv").splitlines()[1:]
    vec = text(evidence / "vec_occ_postshift.tsv").splitlines()[1:]
    chain = text(pc / "chain2_checked.txt").strip().splitlines()
    require(len(pulse) == 4735 and len(vec) == len(chain) == 4736, "invalid pulse/vec counts")
    require("Last unload" in chain[-1] and vec[-1].split()[:2] == ["4735", chain[-1].split()[1]],
            "missing separate final unload")
    singles = []
    patterns = {("0110", "0"): (2, 0), ("0001", "1"): (0, 2), ("0000", "1"): (0, 1)}
    for i, line in enumerate(pulse):
        p = line.split("\t")
        index, row, bits, si = vec[i].split()
        counts = int(p[1]), int(p[3])
        require(i == int(index) == int(p[0]) and chain[i].split()[:3] == [index, row, bits]
                and patterns.get((bits, si)) == counts, f"postshift mismatch: {i}")
        if counts == (0, 1):
            singles.append(i)
    require(singles == [1240, 3117, 4388], "single-edge pattern IDs")
    excerpt = (evidence / "patdb_pulses_5_1240_3117_4388.txt").read_text(encoding="utf-16")
    blocks = re.findall(r"===+ pat(\d+)\.ascii(.*?)(?====+ pat|\Z)", excerpt, re.S)
    events = {int(k): re.findall(r'pulse "[^"]*occ_clk2_inst_tessent_persistent_cell_clock_out_mux_X" (\d+);', s)
              for k, s in blocks}
    require(len(blocks) == 4 and events == {5: ["2", "5"], **{i: ["5"] for i in singles}},
            "PatDB excerpt pulse mismatch")
    return {"checked_patterns": len(pulse), "singles": singles, "patdb_excerpt": events,
            "status": "ARCHIVED_PATDB_EXCERPTS_AND_POSTSHIFT_VERIFIED"}
