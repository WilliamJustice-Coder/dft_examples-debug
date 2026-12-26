set PDK_ROOT ../../tech
set design_name croc_chip
set_context patterns -scan

read_cell_library ${PDK_ROOT}/tessent/ihp-sg13g2_stdcell.tcelllib
read_cell_library ${PDK_ROOT}/tessent/ihp-sg13g2_io.tcelllib
read_cell_library ${PDK_ROOT}/tessent/memories/RM_IHPSG13_1P_256x64_c2_bm_bist.atpglib

set_tsdb_output_directory ./tsdb_trans_jtag12
open_tsdb ../tsdb_outdir
read_design ${design_name} -design_id gate -verbose
set_current_design ${design_name}
set_current_mode edt_trans_jtag12
import_scan_mode edt_mode -fast_capture_mode on

set_static_dft_signal_values int_ltest_en 1
set_static_dft_signal_values output_pad_disable 1
set_static_dft_signal_values tck_occ_en 1

set_system_mode analysis
set_fault_type transition
set_external_capture_options -pll_cycles 12 [lindex [get_timeplate_list] 0]
add_processors localhost:4
read_faults patterns/trans_after_fast5.faults.gz -retain
create_patterns
puts "=== TRANSITION_OPT7_PASS2_JTAG12_TOPUP ==="
report_statistics -detailed_analysis
report_scan_volume
write_patterns patterns/${design_name}_trans_jtag12_parallel.v -verilog -parallel -replace -scan -parameter_list {SIM_KEEP_PATH 1}
write_patterns patterns/${design_name}_trans_jtag12.stil -stil -replace
set_pattern_filtering -sample_per_type 2
write_patterns patterns/${design_name}_trans_jtag12_serial.v -verilog -serial -replace -parameter_list {SIM_KEEP_PATH 1}
exit
