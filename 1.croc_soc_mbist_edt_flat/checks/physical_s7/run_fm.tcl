set ex "$::env(S2)/1.croc_soc_mbist_edt_flat"
set lib "$ex/../tech/synopsys"
read_db [list "$lib/sg13g2_stdcell_typ_1p20V_25C.db" "$lib/ihp-sg13g2_io.db" "$lib/RM_IHPSG13_1P_256x64_c2_bm_bist.db"]
read_verilog -r "$::env(ORIG_VG)"
set_top r:/WORK/croc_chip
read_verilog -i "$::env(D)/routed.clean.vg"
set_top i:/WORK/croc_chip
match
verify
report_status
exit
