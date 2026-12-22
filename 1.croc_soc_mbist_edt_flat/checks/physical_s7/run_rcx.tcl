set ref "$::env(PDK)/libs.ref"
set_thread_count 6
read_lef "$ref/sg13g2_stdcell/lef/sg13g2_tech.lef"
read_lef "$ref/sg13g2_stdcell/lef/sg13g2_stdcell.lef"
read_lef "$ref/sg13g2_io/lef/sg13g2_io.lef"
read_lef "$ref/sg13g2_sram/lef/RM_IHPSG13_1P_256x64_c2_bm_bist.lef"
read_def "$::env(D)/routed.vias.def"
extract_parasitics -ext_model_file "$::env(PDK)/libs.tech/librelane/IHP_rcx_patterns.rules"
write_spef "$::env(D)/routed.spef"
puts "S7_RCX_DONE SPEF_BYTES=[file size "$::env(D)/routed.spef"]"
exit
