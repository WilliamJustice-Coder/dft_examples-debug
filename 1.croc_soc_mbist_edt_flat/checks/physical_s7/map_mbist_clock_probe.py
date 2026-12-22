from pathlib import Path
import re, sys
bench, ref, dut, target = map(Path, sys.argv[1:])
text = bench.read_text()
old = "DUT_inst.i_croc_soc.i_croc.croc_chip_rtl1_tessent_mbist_c1_controller_inst.BIST_CLK"
local = "tessent_persistent_cell_GATING_BIST_CLK"
instance = "i_croc_soc/i_croc/croc_chip_rtl1_tessent_mbist_c1_controller_inst/" + local
assert re.search(r'(?m)^\s*sg13g2_slgcp_1\s+' + local + r'\s*\(\s*\.CLK\s*\(\s*BIST_CLK\s*\)', ref.read_text())
port = re.search(r'(?ms)^\s*sg13g2_slgcp_1\s+\\' + re.escape(instance) + r'\s+\(([^;]+)\)\s*;', dut.read_text())
assert port and re.search(r'\.CLK\s*\(', port[1]), f"CLK pin not found on {instance}"
assert text.count(old) == 1
new = "DUT_inst.\\" + instance + " .CLK"
target.write_text(text.replace(old, new))
print("S6_MBIST_CLOCK_PROBE_CANDIDATE", old, new)
