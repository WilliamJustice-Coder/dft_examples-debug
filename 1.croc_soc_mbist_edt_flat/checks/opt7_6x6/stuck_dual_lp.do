set PDK_ROOT ../../tech
set design_name croc_chip
set_context patterns -scan

read_cell_library ${PDK_ROOT}/tessent/ihp-sg13g2_stdcell.tcelllib
read_cell_library ${PDK_ROOT}/tessent/ihp-sg13g2_io.tcelllib
read_cell_library ${PDK_ROOT}/tessent/memories/RM_IHPSG13_1P_256x64_c2_bm_bist.atpglib

set_tsdb_output_directory ./tsdb_dual_lp
open_tsdb ../tsdb_outdir
read_design ${design_name} -design_id gate -verbose
set_current_design ${design_name}
set_current_mode edt_stuck_dual_lp
import_scan_mode edt_mode

# Enable the inserted ShiftPowerOptions hardware via IJTAG parameter edt_low_power_shift_en = 1
set edt_inst [get_instances -of_icl_instances [get_icl_instances -filter tessent_instrument_type==mentor::edt]]
add_core_instances -instance $edt_inst -parameter_values {edt_low_power_shift_en 1}

set_static_dft_signal_values int_ltest_en 1
set_static_dft_signal_values output_pad_disable 1
set_static_dft_signal_values tck_occ_en 1

set_system_mode analysis
add_processors localhost:4
set_power_control shift on -switching_threshold_percentage 15
set_power_control capture on -switching_threshold_percentage 15 -rejection_threshold_percentage 20 -wsa_peak
report_power_control
add_faults -all
create_patterns
puts "=== STUCK_OPT7_DUAL_LP ==="
report_statistics -detailed_analysis
report_scan_volume
write_patterns patterns/${design_name}_stuck_dual_lp_parallel.v -verilog -parallel -replace -scan -parameter_list {SIM_KEEP_PATH 1}
write_patterns patterns/${design_name}_stuck_dual_lp.stil -stil -replace
set_pattern_filtering -sample_per_type 2
write_patterns patterns/${design_name}_stuck_dual_lp_serial.v -verilog -serial -replace -parameter_list {SIM_KEEP_PATH 1}
exit
