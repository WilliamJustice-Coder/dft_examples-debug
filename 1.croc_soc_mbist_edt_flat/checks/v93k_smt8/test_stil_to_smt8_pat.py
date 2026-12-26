#!/usr/bin/env python3
"""Self-contained unit tests for stil_to_smt8_pat.py (runs without external multi-MB STIL blobs)."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stil_to_smt8_pat as conv


def _build_synthetic_63pin_stil(npat: int = 2, nchain: int = 2) -> str:
    pi = [
        "clk_i", "rst_ni", "ref_clk_i", "jtag_tck_i", "jtag_trst_ni",
        "jtag_tms_i", "jtag_tdi_i", "uart_rx_i", "fetch_en_i",
        "unused0_i", "unused1_i", "unused2_i", "unused3_i", "unused4_i", "unused5_i",
        "tms_p", "trst_p", "tdi_p", "tck_p",
    ]
    po = [
        "jtag_tdo_o", "uart_tx_o", "status_o",
        "unused0_o", "unused1_o", "unused2_o", "unused3_o",
        "unused4_o", "unused5_o", "unused6_o", "unused7_o", "tdo_p",
    ]
    bidi = [f"gpio{i}_io" for i in range(32)]
    in0 = [p for p in pi if p not in ("unused2_i", "tck_p")]
    in1 = ["unused2_i", "tck_p"]
    out0 = [p for p in po if p != "tdo_p"]
    out1 = ["tdo_p"]

    sig_lines = (
        [f'  "{p}" In;' for p in pi]
        + [f'  "{p}" Out;' for p in po]
        + [f'  "{p}" InOut;' for p in bidi]
    )
    q = lambda names: " + ".join(f'"{n}"' for n in names)

    def macro_blk(fill_out: str) -> str:
        return (
            '  Macro "scan_edt_grp1" {\n'
            '    "_edt_croc_chip_rtl2_tessent_edt_c1_inst__edt_block_channel1_unused3_i_" = \\r102 0;\n'
            f'    "_edt_croc_chip_rtl2_tessent_edt_c1_inst__edt_block_channel1_unused4_o_" = {fill_out};\n'
            '    "_edt_croc_chip_rtl2_tessent_edt_c1_inst__edt_block_channel2_unused4_i_" = \\r102 1;\n'
            '    "_edt_croc_chip_rtl2_tessent_edt_c1_inst__edt_block_channel2_unused5_o_" = \\r102 X;\n'
            '    "_edt_croc_chip_rtl2_tessent_edt_c1_inst__edt_block_channel3_unused5_i_" = \\r102 0;\n'
            '    "_edt_croc_chip_rtl2_tessent_edt_c1_inst__edt_block_channel3_unused6_o_" = \\r102 X;\n'
            '  }\n'
        )

    body = [
        '  W "tset_gen_tp1";\n',
        '  V { "_pi_" = \\r19 0; "_po_" = \\r12 X; "_bidi_" = \\r32 Z; }\n',
    ]
    v_cnt = 1
    m_cnt = 0
    for i in range(nchain):
        body.append(f'  "chain_pattern {i}":\n')
        body.append(macro_blk("\\r102 X" if i == 0 else "L \\r100 H L"))
        m_cnt += 1
        body.append('  V { "unused0_i" = 0; "unused2_i" = 1; }\n')
        v_cnt += 1
    for i in range(npat):
        body.append(f'  "pattern {i}":\n')
        body.append(macro_blk("L H \\r100 L"))
        m_cnt += 1
        body.append('  V { "unused0_i" = 0; "clk_i" = 1; }\n')
        v_cnt += 1
    # Final unload Macro
    body.append(macro_blk("H \\r100 L H"))
    m_cnt += 1

    nvec = v_cnt + m_cnt
    ncyc = v_cnt + 102 * m_cnt
    return (
        f"Ann {{* Total count Patterns:{npat} Vectors:{nvec} TesterCycles:{ncyc} *}}\n"
        "Signals {\n" + "\n".join(sig_lines) + "\n}\n"
        "SignalGroups {\n"
        f"  _pi_ = '{q(pi)}';\n"
        f"  _po_ = '{q(po)}';\n"
        f"  _bidi_ = '{q(bidi)}';\n"
        f"  input_time_gen_0 = '{q(in0)}';\n"
        f"  input_time_gen_1 = '{q(in1)}';\n"
        f"  output_time_gen_0 = '{q(out0)}';\n"
        f"  output_time_gen_1 = '{q(out1)}';\n"
        "}\n"
        'WaveformTable "tset_gen_tp1" {\n'
        "  Period '40ns';\n"
        "  Waveforms {\n"
        "    output_time_gen_0 { LHXT { '10ns' L/H/X/T; } }\n"
        "    output_time_gen_1 { LHXT { '29ns' L/H/X/T; } }\n"
        "  }\n"
        "}\n"
        'Pattern "scan_test" {\n' + "".join(body) + "}\n"
    )


class TestStilToSmt8Pat(unittest.TestCase):
    def test_expand_rle(self):
        self.assertEqual(conv.expand_rle(r"1 \r3 0 H"), ["1", "0", "0", "0", "H"])

    def test_roundtrip_and_five_negative_guards(self):
        with tempfile.TemporaryDirectory() as td:
            stil_p = os.path.join(td, "synth.stil")
            pat_p = os.path.join(td, "synth.pat")
            Path(stil_p).write_text(_build_synthetic_63pin_stil(npat=3, nchain=2), encoding="utf-8")

            parsed = conv.parse_stil(stil_p, profile="custom", expected_patterns=3, expected_chains=2)
            self.assertEqual(parsed["ncyc"], 1 + 5 + 6 * 102)
            conv.write_smt8_pat(parsed, pat_p)
            ver = conv.verify_pat_roundtrip(pat_p, parsed)
            self.assertEqual(ver["diffs"], 0)
            self.assertEqual(ver["pins"], 63)

            neg = conv.run_negative_tests(stil_p, pat_p, parsed, os.path.join(td, "neg"))
            self.assertEqual(len(neg), 5)
            for item in neg:
                self.assertTrue(item["caught"], item)

            # Also verify --expected-patterns catches dropping a whole pattern + recounting header
            Path(stil_p).write_text(_build_synthetic_63pin_stil(npat=2, nchain=2), encoding="utf-8")
            with self.assertRaises(SystemExit):
                conv.parse_stil(stil_p, profile="custom", expected_patterns=3, expected_chains=2)

    def test_6x6_opt7_roundtrip_and_five_negative_guards(self):
        pi = [
            "clk_i", "rst_ni", "ref_clk_i", "jtag_tck_i", "jtag_trst_ni",
            "jtag_tms_i", "jtag_tdi_i", "uart_rx_i", "fetch_en_i",
            "unused0_i", "unused1_i", "unused2_i", "unused3_i", "unused4_i", "unused5_i",
            "tms_p", "trst_p", "tdi_p", "tck_p",
        ]
        po = [
            "jtag_tdo_o", "uart_tx_o", "status_o",
            "unused0_o", "unused1_o", "unused2_o", "unused3_o",
            "unused4_o", "unused5_o", "unused6_o", "unused7_o", "tdo_p",
        ]
        bidi = [f"gpio{i}_io" for i in range(32)]
        in0 = [p for p in pi if p not in ("unused2_i", "tck_p")]
        in1 = ["unused2_i", "tck_p"]
        out0 = [p for p in po if p != "tdo_p"]
        out1 = ["tdo_p"]
        ch_pairs = [
            (1, "unused3_i", "unused4_o"),
            (2, "unused4_i", "unused5_o"),
            (3, "unused5_i", "unused6_o"),
            (4, "uart_rx_i", "unused7_o"),
            (5, "fetch_en_i", "unused2_o"),
            (6, "ref_clk_i", "unused3_o"),
        ]
        q = lambda names: " + ".join(f'"{n}"' for n in names)
        sig_lines = (
            [f'  "{p}" In;' for p in pi]
            + [f'  "{p}" Out;' for p in po]
            + [f'  "{p}" InOut;' for p in bidi]
        )
        sg_scan = []
        for idx, si, so in ch_pairs:
            sg_scan.append(f'  "_edt_croc_chip_rtl2_tessent_edt_c1_inst__edt_block_channel{idx}_{si}_" = \'"{si}"\' {{ScanIn 45;}}')
            sg_scan.append(f'  "_edt_croc_chip_rtl2_tessent_edt_c1_inst__edt_block_channel{idx}_{so}_" = \'"{so}"\' {{ScanOut 45;}}')

        def macro_blk(fill_out: str) -> str:
            lines = ['  Macro "scan_edt_grp1" {']
            for idx, si, so in ch_pairs:
                lines.append(f'    "_edt_croc_chip_rtl2_tessent_edt_c1_inst__edt_block_channel{idx}_{si}_" = \\r45 0;')
                fout = fill_out if idx == 1 else "\\r45 X"
                lines.append(f'    "_edt_croc_chip_rtl2_tessent_edt_c1_inst__edt_block_channel{idx}_{so}_" = {fout};')
            lines.append("  }\n")
            return "\n".join(lines)

        body = [
            '  W "tset_gen_tp1";\n',
            '  V { "_pi_" = \\r19 0; "_po_" = \\r12 X; "_bidi_" = \\r32 Z; }\n',
        ]
        v_cnt, m_cnt = 1, 0
        for i in range(2):
            body.append(f'  "chain_pattern {i}":\n')
            body.append(macro_blk("\\r45 X" if i == 0 else "L \\r43 H L"))
            m_cnt += 1
            body.append('  V { "unused0_i" = 0; "unused2_i" = 1; }\n')
            v_cnt += 1
        for i in range(3):
            body.append(f'  "pattern {i}":\n')
            body.append(macro_blk("L H \\r43 L"))
            m_cnt += 1
            body.append('  V { "unused0_i" = 0; "clk_i" = 1; }\n')
            v_cnt += 1
        body.append(macro_blk("H \\r43 L H"))
        m_cnt += 1
        nvec = v_cnt + m_cnt
        ncyc = v_cnt + 45 * m_cnt
        stil_txt = (
            f"Ann {{* Total count Patterns:3 Vectors:{nvec} TesterCycles:{ncyc} *}}\n"
            "Signals {\n" + "\n".join(sig_lines) + "\n}\n"
            "SignalGroups {\n"
            f"  _pi_ = '{q(pi)}';\n"
            f"  _po_ = '{q(po)}';\n"
            f"  _bidi_ = '{q(bidi)}';\n"
            f"  input_time_gen_0 = '{q(in0)}';\n"
            f"  input_time_gen_1 = '{q(in1)}';\n"
            f"  output_time_gen_0 = '{q(out0)}';\n"
            f"  output_time_gen_1 = '{q(out1)}';\n"
            + "\n".join(sg_scan) + "\n}\n"
            'WaveformTable "tset_gen_tp1" {\n'
            "  Period '40ns';\n"
            "  Waveforms {\n"
            "    output_time_gen_0 { LHXT { '10ns' L/H/X/T; } }\n"
            "    output_time_gen_1 { LHXT { '29ns' L/H/X/T; } }\n"
            "  }\n"
            "}\n"
            'Pattern "scan_test" {\n' + "".join(body) + "}\n"
        )
        with tempfile.TemporaryDirectory() as td:
            stil_p = os.path.join(td, "synth6x6.stil")
            pat_p = os.path.join(td, "synth6x6.pat")
            Path(stil_p).write_text(stil_txt, encoding="utf-8")
            parsed = conv.parse_stil(stil_p, profile="custom", expected_patterns=3, expected_chains=2)
            self.assertEqual(parsed["scan_len"], 45)
            self.assertEqual(parsed["shift_channels"], 6)
            self.assertEqual(parsed["ncyc"], 1 + 5 + 6 * 45)
            conv.write_smt8_pat(parsed, pat_p)
            ver = conv.verify_pat_roundtrip(pat_p, parsed)
            self.assertEqual(ver["diffs"], 0)
            neg = conv.run_negative_tests(stil_p, pat_p, parsed, os.path.join(td, "neg"))
            self.assertEqual(len(neg), 5)
            for item in neg:
                self.assertTrue(item["caught"], item)


if __name__ == "__main__":
    unittest.main()
