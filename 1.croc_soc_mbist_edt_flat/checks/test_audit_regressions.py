"""Croc 审计回归。传入已生成的 DFT-008 目录。本测试不调用现场工具。"""
import argparse
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import cycle_compare as cc
from croc_evidence import verify_files
from croc_evidence_root import package_root
from timing.merge_sdf_setuphold import merge_sdf_text


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, obj):
    path.write_text(json.dumps(obj), encoding="utf-8")


class Timing(unittest.TestCase):
    setup = "(SETUP D (posedge CK) (1:2:3))"
    hold = "(HOLD D (posedge CK) (-1::2))"

    def test_two_blocks_preserve_edges_limits_and_other_checks(self):
        body = "(TIMINGCHECK " + self.setup + self.hold + "(WIDTH (posedge CK) (2)))"
        out, stats = merge_sdf_text("(DELAYFILE (CELL " + body + ")(CELL " + body.replace(")(", ")\n(") + "))")
        self.assertEqual(stats["merged_setuphold"], 2)
        self.assertEqual(out.count("(SETUPHOLD D (posedge CK) (1:2:3) (-1::2))"), 2)
        self.assertEqual(out.count("(WIDTH"), 2)

    def test_ambiguous_or_missing(self):
        for bad in ("", self.setup, self.hold, self.setup*2+self.hold, self.setup+self.hold*2,
                    self.setup+self.hold.replace("CK", "CLK"), self.setup+self.hold.replace("D ", "D2 "),
                    self.setup.replace(" D ", " (COND A D) ")+self.hold):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                merge_sdf_text("(TIMINGCHECK "+bad+")")
        with self.assertRaises(ValueError):
            merge_sdf_text("(TIMINGCHECK "+self.setup+")(TIMINGCHECK "+self.hold+")")


class Bundle(unittest.TestCase):
    root = bundle = None

    def setUp(self):
        if self.bundle is None:
            self.skipTest("请直接运行并传入 --bundle")
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.work = Path(t.name)

    def test_evidence(self):
        files = verify_files(self.root)
        for item in files:
            dest = self.work/item
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.root/item, dest)
        verify_files(self.work)
        for suffix in (".vg", ".stil", "transcript"):
            name = next(p for p in files if p.endswith(suffix))
            with self.subTest(name=name):
                dest = self.work/name
                dest.write_bytes(b"unrelated\n")
                with self.assertRaisesRegex(ValueError, "missing or altered"):
                    verify_files(self.work)
                dest.unlink()
                with self.assertRaisesRegex(ValueError, "missing or altered"):
                    verify_files(self.work)
                shutil.copyfile(self.root/name, dest)

    def test_converter_provenance(self):
        meta = load(self.bundle/"src_stuck_3_all_63.meta.json")
        p = self.work/"dummy.txt"
        p.write_bytes(b"fixture")
        target = dict(meta, data_origin="target_converter_export", ref_file=str(p),
                      ref_sha256=cc.sha256_file(p), derived_from_source_ref_sha256=meta["ref_sha256"],
                      csv_sha256=cc.sha256_file(p))
        self.assertFalse(cc.check_target(p, target, meta, meta["pins"], False))
        for key in ("profile", "derived_from_source_ref_sha256", "csv_sha256", "ref_sha256"):
            bad = target.copy()
            del bad[key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                cc.check_target(p, bad, meta, meta["pins"], False)
        fewer = meta["pins"][:49]
        with self.assertRaisesRegex(ValueError, "all_63"):
            cc.check_target(p, dict(target, pins=fewer, pin_count=49), meta, fewer, False)

    def check_scan(self, profile):
        src = self.bundle/f"src_{profile}_all_63.csv"
        sm = src.with_suffix(".meta.json")
        tgt, tm = self.work/"target.csv", self.work/"target.json"
        meta = dict(load(sm), data_origin="synthetic_test_target", is_synthetic=True)
        shutil.copyfile(src, tgt)
        save(tm, meta)
        rc, report = cc.compare_tables(src, sm, tgt, tm, None, None)
        self.assertEqual(rc, 0, report)
        self.assertTrue(report["diagnostic_only"])
        self.assertFalse(report["v93000_validated"])
        before = b"\n204,102,1,unused3_i,In,drive,0,0,0,0ns:D,"
        after  = b"\n204,102,1,unused3_i,In,drive,1,0,0,0ns:U,"
        data = tgt.read_bytes()
        self.assertEqual(data.count(before), 1)
        tgt.write_bytes(data.replace(before, after))
        del data
        digest = cc.sha256_file(tgt)
        save(tm, dict(meta, csv_sha256=digest))
        rc, report = cc.compare_tables(src, sm, tgt, tm, None, None)
        self.assertEqual(rc, 2, report)
        diff = report["first_diff"]
        self.assertEqual((diff["pin"], diff["source_cycle0"]), ("unused3_i", 204))
        if profile == "stuck_3":
            # 源、目标同时被改且摘要也更新，仍需由原始 STIL 识别。
            fake = self.work/"source.csv"
            shutil.copyfile(tgt, fake)
            fm = self.work/"source.json"
            save(fm, dict(load(sm), csv_sha256=digest))
            rc, report = cc.compare_tables(fake, fm, tgt, tm, None, None)
            self.assertEqual(rc, 1, report)
            self.assertIn("regenerated", report["reason"])

    def test_scan_3(self):
        self.check_scan("stuck_3")

    def test_scan_64(self):
        self.check_scan("stuck_64")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True, type=Path)
    parser.add_argument("--pkg-root", type=Path)
    args = parser.parse_args()
    Bundle.root, Bundle.bundle = package_root(args.pkg_root), args.bundle
    unittest.main(argv=["audit"], verbosity=2)
