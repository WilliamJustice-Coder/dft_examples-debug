set PDK_ROOT ../../tech
set design_name croc_chip
set_context patterns -scan

read_cell_library ${PDK_ROOT}/tessent/ihp-sg13g2_stdcell.tcelllib
read_cell_library ${PDK_ROOT}/tessent/ihp-sg13g2_io.tcelllib
read_cell_library ${PDK_ROOT}/tessent/memories/RM_IHPSG13_1P_256x64_c2_bm_bist.atpglib

set_tsdb_output_directory ./tsdb_3detect
open_tsdb ../tsdb_outdir
read_design ${design_name} -design_id gate -verbose
set_current_design ${design_name}
set_current_mode edt_stuck_3detect
import_scan_mode edt_mode

set_static_dft_signal_values int_ltest_en 1
set_static_dft_signal_values output_pad_disable 1
set_static_dft_signal_values tck_occ_en 1

set_system_mode analysis
add_processors localhost:4
set_multiple_detection -guaranteed_atpg_detections 3
add_faults -all
create_patterns
puts "=== STUCK_OPT7_3DETECT ==="
report_statistics -detailed_analysis
report_scan_volume
write_patterns patterns/${design_name}_stuck_3detect_parallel.v -verilog -parallel -replace -scan -parameter_list {SIM_KEEP_PATH 1}
write_patterns patterns/${design_name}_stuck_3detect.stil -stil -replace
exit
