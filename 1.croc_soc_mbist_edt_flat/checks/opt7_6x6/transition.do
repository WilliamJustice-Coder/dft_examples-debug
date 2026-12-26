#! /bin/sh -f
#\
exec tessent -shell -log logfiles/transition.log -replace -dofile "$0"

set PDK_ROOT ../../tech
set design_name croc_chip
set_context patterns -scan

read_cell_library ${PDK_ROOT}/tessent/ihp-sg13g2_stdcell.tcelllib
read_cell_library ${PDK_ROOT}/tessent/ihp-sg13g2_io.tcelllib
read_cell_library ${PDK_ROOT}/tessent/memories/RM_IHPSG13_1P_256x64_c2_bm_bist.atpglib

set_tsdb_output_directory ../tsdb_outdir
read_design ${design_name} -design_id gate -verbose
set_current_design ${design_name}
set_current_mode edt_transition
import_scan_mode edt_mode -fast_capture_mode on -verbose

set_static_dft_signal_values int_ltest_en 1
set_static_dft_signal_values output_pad_disable 1
set_static_dft_signal_values tck_occ_en 1

add_rtl_to_gates_mapping -instance_name_map_list {croc_chip_rtl1_tessent_bscan_interface_I/tessent_persistent_cell_output_pad_disable_buf/y croc_chip_rtl1_tessent_bscan_interface_I/tessent_persistent_cell_output_pad_disable_buf/X}
add_rtl_to_gates_mapping -instance_name_map_list {croc_chip_rtl1_tessent_bscan_interface_I/tessent_persistent_cell_bscan_clamp_enable_buf/y croc_chip_rtl1_tessent_bscan_interface_I/tessent_persistent_cell_bscan_clamp_enable_buf/X}
add_rtl_to_gates_mapping -instance_name_map_list {croc_chip_rtl1_tessent_bscan_interface_I/tessent_persistent_cell_int_ltest_en_buf/y croc_chip_rtl1_tessent_bscan_interface_I/tessent_persistent_cell_int_ltest_en_buf/X}

set_system_mode analysis
set_fault_type transition
set_external_capture_options -pll_cycles 12 [lindex [get_timeplate_list] 0]
add_processors localhost:4
add_faults -all
create_patterns
puts "=== TRANSITION_OPT7_UNIFIED_12CYC ==="
report_statistics -detailed_analysis
report_scan_volume
write_tsdb_data -replace

write_patterns patterns/${design_name}_transition_parallel.v -verilog -parallel -replace -scan -parameter_list {SIM_KEEP_PATH 1}
write_patterns patterns/${design_name}_transition.stil -stil -replace
set_pattern_filtering -sample_per_type 2
write_patterns patterns/${design_name}_transition_serial.v -verilog -serial -replace -parameter_list {SIM_KEEP_PATH 1}
exit
