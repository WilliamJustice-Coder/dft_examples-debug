set PDK_ROOT ../../tech
set design_name croc_chip
set_context patterns -scan

read_cell_library ${PDK_ROOT}/tessent/ihp-sg13g2_stdcell.tcelllib
read_cell_library ${PDK_ROOT}/tessent/ihp-sg13g2_io.tcelllib
read_cell_library ${PDK_ROOT}/tessent/memories/RM_IHPSG13_1P_256x64_c2_bm_bist.atpglib

set_tsdb_output_directory ./tsdb_trans_dualwin
open_tsdb ../tsdb_outdir
read_design ${design_name} -design_id gate -verbose
set_current_design ${design_name}
set_current_mode edt_trans_fast5
import_scan_mode edt_mode -fast_capture_mode on

# Pass 1: Disable slow jtag_tck_i OCC fast capture & tie jtag_tck_i to C0 so ONLY 10ns clk_i OCC fires in 5 cycles (200ns)!
set occ_slow [get_instances -of_icl_instances [get_icl_instances *occ_clk2*]]
add_core_instances -instance $occ_slow -parameter_values {fast_capture_mode off}

set_static_dft_signal_values int_ltest_en 1
set_static_dft_signal_values output_pad_disable 1
set_static_dft_signal_values tck_occ_en 1

set_system_mode analysis
set_fault_type transition
set_external_capture_options -pll_cycles 5 [lindex [get_timeplate_list] 0]
add_processors localhost:4
add_faults -all
create_patterns
puts "=== TRANSITION_OPT7_PASS1_FAST5 ==="
report_statistics -detailed_analysis
report_scan_volume
write_faults patterns/trans_after_fast5.faults.gz -all -replace
write_patterns patterns/${design_name}_trans_fast5_parallel.v -verilog -parallel -replace -scan -parameter_list {SIM_KEEP_PATH 1}
write_patterns patterns/${design_name}_trans_fast5.stil -stil -replace
set_pattern_filtering -sample_per_type 2
write_patterns patterns/${design_name}_trans_fast5_serial.v -verilog -serial -replace -parameter_list {SIM_KEEP_PATH 1}
exit
