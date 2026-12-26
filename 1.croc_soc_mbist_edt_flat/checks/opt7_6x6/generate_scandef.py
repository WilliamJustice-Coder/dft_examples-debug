#!/usr/bin/env python3
"""Generate IEEE DEF 5.8 SCANDEF from Tessent Step 4 scan_chains.rpt & scan_cells.list."""
import os
import re
import sys
from collections import defaultdict

BASE = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("EXAMPLE_DIR", ".")
CHAINS_RPT = os.path.join(BASE, "4.insert_scan", "scan_chains.rpt")
CELLS_LIST = os.path.join(BASE, "4.insert_scan", "scan_cells.list")
OUT_SCANDEF = os.path.join(BASE, "4.insert_scan", "croc_chip.scandef")

REORDERABLE_TYPES = {
    "sg13g2_sdfrbpq_1",
    "sg13g2_sdfrbpq_2",
    "sg13g2_sdfrbp_1",
    "sg13g2_sdfrbp_2",
    "sg13g2_sdfbbp_1",
    "sg13g2_sdfbbp_2",
}

def clean_inst(path: str) -> str:
    """Strip leading '/' and normalize Verilog escaped identifiers for DEF 5.8."""
    p = path.strip()
    if p.startswith("/"):
        p = p[1:]
    # Tessent prints escaped Verilog segments like '/\gen_sram_bank[0].i_sram /'.
    # In ICC2 hierarchical DEF names, remove leading '\' and trailing space around '/'.
    parts = [seg.strip() for seg in p.split("/")]
    norm = []
    for seg in parts:
        if not seg:
            continue
        if seg.startswith("\\"):
            seg = seg[1:].strip()
        norm.append(seg)
    return "/".join(norm)

def parse_chains(path: str):
    chains = []
    text = open(path).read()
    pat = re.compile(
        r"chain\s*=\s*(\S+)\s+group\s*=\s*(\S+)\s+input\s*=\s*(\S+)\s+output\s*=\s*(\S+)\s+length\s*=\s*(\d+)"
    )
    for m in pat.finditer(text):
        cname, grp, cin, cout, clen = m.groups()
        # Map hierarchical edt_scan_in[k]/edt_scan_out[k] to Tessent persistent leaf buffers
        m_in = re.search(r"edt_scan_in\[(\d+)\]", cin)
        m_out = re.search(r"edt_scan_out\[(\d+)\]", cout)
        if m_in and m_out:
            kin, kout = m_in.group(1), m_out.group(1)
            start_inst = f"croc_chip_rtl2_tessent_edt_c1_inst/tessent_persistent_cell_edt_scan_in_{kin}_buf"
            start_pin = "X"
            stop_inst = f"croc_chip_rtl2_tessent_edt_c1_inst/tessent_persistent_cell_edt_scan_out_{kout}_buf"
            stop_pin = "A"
        else:
            in_parts = cin.lstrip("/").rsplit("/", 1)
            out_parts = cout.lstrip("/").rsplit("/", 1)
            start_inst, start_pin = in_parts[0], in_parts[1]
            stop_inst, stop_pin = out_parts[0], out_parts[1]
        chains.append({
            "name": cname,
            "group": grp,
            "start_inst": start_inst,
            "start_pin": start_pin,
            "stop_inst": stop_inst,
            "stop_pin": stop_pin,
            "length": int(clen),
        })
    return chains

def parse_cells(path: str):
    """Parse scan_cells.list robustly, anchoring on sg13g2_* cell type."""
    by_chain = defaultdict(list)
    row_re = re.compile(
        r"^\s*(\d+|-)\s+(\S+)(?:\s+\([^)]*\))?(?:\s+grp\d+)?\s+(/\S.*?\S)\s+(sg13g2_\S+)\s+(?:(Q_N|Q)\s+)?(.+?)\s+\(([+-])\)\s*$"
    )
    skipped = []
    for lineno, line in enumerate(open(path), 1):
        if "sg13g2_" not in line:
            continue
        m = row_re.match(line)
        if not m:
            skipped.append((lineno, line.rstrip()))
            continue
        idx, cname, inst_raw, ctype, opin, clk_raw, edge = m.groups()
        opin = opin or "Q"
        clk = clk_raw.strip()
        by_chain[cname].append({
            "idx": idx,
            "inst": clean_inst(inst_raw),
            "ctype": ctype,
            "in_pin": "SCD" if ctype in REORDERABLE_TYPES else "D",
            "out_pin": opin,
            "clk": clk,
            "edge": edge,
        })
    if skipped:
        print(f"WARNING: {len(skipped)} sg13g2_ lines not parsed!", file=sys.stderr)
        for ln, txt in skipped[:10]:
            print(f"  L{ln}: {txt}", file=sys.stderr)
    return by_chain

def is_reorderable(cell: dict, chain_name: str) -> bool:
    if chain_name in ("occ_chain0", "not_occ196"):
        return False
    if cell["idx"] == "-":
        return False
    if cell["ctype"] not in REORDERABLE_TYPES:
        return False
    if cell["out_pin"] != "Q":
        return False
    if "tessent_persistent" in cell["inst"] or "occ_control" in cell["inst"]:
        return False
    return True

def partition_key(clk: str, edge: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9_]", "_", clk)
    safe = re.sub(r"_+", "_", safe).strip("_")
    return f"p_{safe}_{'pos' if edge == '+' else 'neg'}"

def main():
    chains = parse_chains(CHAINS_RPT)
    by_chain = parse_cells(CELLS_LIST)
    assert len(chains) == 200, f"Expected 200 chains, got {len(chains)}"

    total_cells = 0
    floating_cells = 0
    ordered_cells = 0
    floating_segments = 0

    lines = [
        "VERSION 5.8 ;",
        'DIVIDERCHAR "/" ;',
        'BUSBITCHARS "[]" ;',
        "DESIGN croc_chip ;",
        "",
    ]
    chain_blocks = []

    for ch in chains:
        cname = ch["name"]
        cells_out_to_in = by_chain.get(cname, [])
        assert cells_out_to_in, f"No cells found for chain {cname}"
        # Reverse: DEF 5.8 flows START (scan_in) -> STOP (scan_out)
        cells = list(reversed(cells_out_to_in))
        total_cells += len(cells)

        # Find all maximal contiguous reorderable runs (length >= 2, same clock & edge)
        runs = []
        i = 0
        n = len(cells)
        while i < n:
            if is_reorderable(cells[i], cname):
                j = i + 1
                while (
                    j < n
                    and is_reorderable(cells[j], cname)
                    and cells[j]["clk"] == cells[i]["clk"]
                    and cells[j]["edge"] == cells[i]["edge"]
                ):
                    j += 1
                if j - i >= 2:
                    runs.append((i, j))
                i = j
            else:
                i += 1

        best_run = max(runs, key=lambda r: r[1] - r[0]) if runs else None
        if best_run is None:
            # Non-reorderable chain (e.g. occ_chain0 / SIB chain) left untouched outside SCANDEF
            ordered_cells += n
            continue

        bs, be = best_run
        # CRITICAL: Never allow a non-scan flip-flop's functional D pin (e.g., CDC synchronizer
        # sg13g2_dfrbpq_1/D) to act as + STOP, because rewiring + STOP would break its functional D!
        # Lockup latches (sg13g2_dllr_1 / sg13g2_dlhq_1) are scan-only and safe as + STOP.
        if be < n and cells[be]["in_pin"] == "D" and "dfrbp" in cells[be]["ctype"]:
            be -= 1
        if be - bs < 2:
            ordered_cells += n
            continue

        ordered_cells += bs + (n - be)
        floating_segments += 1
        floating_cells += (be - bs)

        # Anchor START immediately upstream of the FLOATING segment and STOP immediately downstream
        # (so trailing lockup latches, CDC sync FFs, OCC & SIB registers are 100% locked outside!)
        if bs > 0:
            s_inst, s_pin = cells[bs - 1]["inst"], cells[bs - 1]["out_pin"]
        else:
            s_inst, s_pin = ch["start_inst"], ch["start_pin"]
        if be < n:
            e_inst, e_pin = cells[be]["inst"], cells[be]["in_pin"]
        else:
            e_inst, e_pin = ch["stop_inst"], ch["stop_pin"]

        dom = cells[bs]
        pkey = partition_key(dom["clk"], dom["edge"])

        blk = [
            f"  - {cname}",
            f"    + PARTITION {pkey}",
            f"    + START {s_inst} {s_pin}",
            "    + FLOATING",
        ]
        for c in cells[bs:be]:
            blk.append(f"      {c['inst']} ( IN {c['in_pin']} ) ( OUT {c['out_pin']} )")
        blk.append(f"    + STOP {e_inst} {e_pin}")
        blk.append("  ;")
        chain_blocks.append("\n".join(blk))

    lines.append(f"SCANCHAINS {len(chain_blocks)} ;")
    lines.extend(chain_blocks)
    lines.append("END SCANCHAINS")
    lines.append("END DESIGN")

    with open(OUT_SCANDEF, "w") as f:
        f.write("\n".join(lines) + "\n")

    print(f"SCANDEF_WRITTEN: {OUT_SCANDEF}")
    print(f"SCANCHAINS={len(chain_blocks)} (of {len(chains)} total) TOTAL_CELLS={total_cells} FLOATING={floating_cells} ({100.0*floating_cells/total_cells:.1f}%) FIXED_OUTSIDE={ordered_cells}")

if __name__ == "__main__":
    main()
