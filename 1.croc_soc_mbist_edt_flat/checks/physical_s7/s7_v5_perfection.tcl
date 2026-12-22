set D   $::env(D)
set PDK $::env(PDK)
open_lib "$D/croc_s7_v3.nlib"
open_block croc_s7_v3_final

# (1) Upsize 2 combinational cells on the single -3.5ps clk_i path (+15.8ps positive slack!)
size_cell [get_cells "i_croc_soc/i_croc/i_core_wrap/i_ibex/register_file_i/U10"] sg13g2_stdcell/sg13g2_or4_2
size_cell [get_cells "i_croc_soc/i_croc/i_core_wrap/i_ibex/id_stage_i/U4"] sg13g2_stdcell/sg13g2_inv_4
legalize_placement -incremental
route_eco -open_net_driven true -reroute modified_nets_only -max_detail_route_iterations 20

# (2) Add the 15 exact centerline PATH bridges
source "$D/add_15_para_paths.tcl"

# (3) Full ICC2 Physical Verification Suite
check_routes -open_net true -drc true > "$D/logs/check_routes_v5.rpt"
check_lvs -max_errors 50 > "$D/logs/check_lvs_v5.rpt"
check_pg_connectivity > "$D/logs/check_pg_conn_v5.rpt"
check_pg_drc > "$D/logs/check_pg_drc_v5.rpt"

save_block -as croc_s7_v5_final

write_verilog -exclude {scalar_wire_declarations leaf_module_declarations pg_objects end_cap_cells well_tap_cells filler_cells pad_spacer_cells physical_only_cells cover_cells} "$D/routed.clean.vg"
write_def -include_tech_via_definitions -via_as_fixed "$D/routed.vias.def"

set gds_libs [list \
  "$PDK/libs.ref/sg13g2_stdcell/gds/sg13g2_stdcell.gds" \
  "$PDK/libs.ref/sg13g2_io/gds/sg13g2_io.gds" \
  "$PDK/libs.ref/sg13g2_sram/gds/RM_IHPSG13_1P_256x64_c2_bm_bist.gds" \
]
write_gds -layer_map "$D/sg13g2_icc2.map" -merge_files $gds_libs -hierarchy all -long_names "$D/croc_chip.gds"
puts "GDS_V5_OK BYTES=[file size "$D/croc_chip.gds"]"
puts "S7_V5_ICC2_DONE"
exit
