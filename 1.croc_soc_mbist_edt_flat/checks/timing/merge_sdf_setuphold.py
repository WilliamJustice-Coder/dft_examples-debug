#!/usr/bin/env python3
"""把本工程 DC 输出的独立 SETUP / HOLD 转为合并检查。遇到歧义则停止。"""
from __future__ import annotations

import argparse
import re
import sys
import tempfile
from pathlib import Path

_TOKEN = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|[()]|[^\s()"]+', re.S)
_NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
_LIMIT = re.compile(rf"(?:{_NUMBER}|(?:{_NUMBER})?:(?:{_NUMBER})?:(?:{_NUMBER})?)")


def blocks(text):
    """仅保留 TIMINGCHECK 子树。其他部分按原字节区间复制。"""
    stack = []
    start = None
    for match in _TOKEN.finditer(text):
        token = match[0]
        if token.startswith(("//", "/*")):
            continue
        if token == "(":
            stack.append([match.start(), []])
        elif token == ")":
            if not stack:
                raise ValueError("unexpected closing parenthesis")
            offset, node = stack.pop()
            if start is not None:
                if offset == start:
                    yield start, match.end(), node
                    start = None
                else:
                    stack[-1][1].append(node)
        elif stack:
            if token.upper() == "TIMINGCHECK":
                if start is not None or stack[-1][1]:
                    raise ValueError("nested or malformed TIMINGCHECK")
                start = stack[-1][0]
            if start is not None:
                stack[-1][1].append(token)
    if stack:
        raise ValueError("unclosed SDF expression")


def render(node):
    if isinstance(node, list):
        return "(" + " ".join(map(render, node)) + ")"
    return node


def endpoint(node):
    if isinstance(node, str) and node:
        return node
    if isinstance(node, list) and len(node) == 2 and node[0] in ("posedge", "negedge") and isinstance(node[1], str):
        return render(node)
    if isinstance(node, list) and len(node) == 3 and node[0] == "COND":
        endpoint(node[2])
        return render(node)
    raise ValueError(f"unsupported timing condition: {render(node)}")


def validate_limit(value):
    if (not isinstance(value, list) or len(value) != 1 or not isinstance(value[0], str)
            or value[0] == "::" or not _LIMIT.fullmatch(value[0])):
        raise ValueError(f"unsupported timing limit: {render(value)}")


def merge_sdf_text(text):
    stats = dict(blocks=0, setup_in=0, hold_in=0, merged_setuphold=0,
                 unmatched_setup=0, unmatched_hold=0)
    result = []
    cursor = 0
    for start, end, block in blocks(text):
        stats["blocks"] += 1
        checks = {}
        combined = set()
        other = []
        for entry in block[1:]:
            if not isinstance(entry, list) or not entry or not isinstance(entry[0], str):
                raise ValueError(f"invalid TIMINGCHECK entry near byte {start}")
            kind = entry[0].upper()
            if kind not in ("SETUP", "HOLD", "SETUPHOLD"):
                if re.search(r"\(\s*(?:SETUP|HOLD|SETUPHOLD)\b", render(entry), re.I):
                    raise ValueError("nested timing checks are unsupported")
                other.append(render(entry))
                continue
            if len(entry) != (5 if kind == "SETUPHOLD" else 4):
                raise ValueError(f"unsupported {kind} syntax: {render(entry)}")
            key = (endpoint(entry[1]), endpoint(entry[2]))
            for value in entry[3:]:
                validate_limit(value)
            if key in combined or (kind == "SETUPHOLD" and key in checks):
                raise ValueError(f"overlapping SETUPHOLD in block {stats['blocks']}: {key}")
            if kind == "SETUPHOLD":
                combined.add(key)
                other.append(render(entry))
                continue
            pair = checks.setdefault(key, {})
            if kind in pair:
                raise ValueError(f"duplicate {kind} in block {stats['blocks']}: {key}")
            pair[kind] = render(entry[3])
            stats[kind.lower() + "_in"] += 1
        out = []
        for (data, clk), pair in checks.items():
            if len(pair) == 2:
                out.append(f"(SETUPHOLD {data} {clk} {pair['SETUP']} {pair['HOLD']})")
                stats["merged_setuphold"] += 1
            elif "HOLD" in pair and len(pair) == 1:
                # Preserve standalone latch/async HOLD checks (e.g. sg13g2_dllr_1 RESET_B vs GATE_N)
                out.append(f"(HOLD {data} {clk} {pair['HOLD']})")
                stats["unmatched_hold"] += 1
            else:
                raise ValueError(f"unpaired {list(pair)} in block {stats['blocks']}: {data} {clk}")
        result.append(text[cursor:start])
        result.append("(TIMINGCHECK\n    " + "\n    ".join(out + other) + "\n)")
        cursor = end
    if not (
        stats["setup_in"] == stats["merged_setuphold"] > 0
        and stats["hold_in"] == stats["merged_setuphold"] + stats["unmatched_hold"]
    ):
        raise ValueError("no complete SETUP/HOLD pairs, or constraint counts disagree")
    result.append(text[cursor:])
    return "".join(result), stats


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_sdf", type=Path)
    parser.add_argument("output_sdf", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.input_sdf.resolve() == args.output_sdf.resolve():
            raise ValueError("choose a separate output file")
        merged, stats = merge_sdf_text(args.input_sdf.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory(dir=args.output_sdf.parent) as tmp:
            p = Path(tmp) / "merged.sdf"
            p.write_bytes(merged.encode("utf-8"))
            p.replace(args.output_sdf)
    except (OSError, ValueError) as exc:
        print(f"SDF_MERGE_FAILED: {exc}", file=sys.stderr)
        return 1
    print("SDF_MERGE_OK", *(f"{key}={value}" for key, value in stats.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
