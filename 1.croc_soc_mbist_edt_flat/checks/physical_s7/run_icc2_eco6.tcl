set sh_continue_on_error false
set_host_options -max_cores 6
set D6 "$::env(D6)"
open_lib "$D6/croc_eco6.nlib"
open_block -edit croc_eco5_routed

# counter_hi (-0.10 ns left): upgrade eco5_uskew_0 dlygate4sd2_1 -> dlygate4sd3_1 + add 1 buf_4 (total +0.16 ns; hold margin still >0.10 ns)
size_cell [get_cells eco5_uskew_0] sg13g2_stdcell/sg13g2_dlygate4sd3_1
size_cell [get_cells eco5_scdh_0]  sg13g2_stdcell/sg13g2_dlygate4sd3_1
set loc0 [get_attribute [get_cells eco5_uskew_0] origin]
insert_buffer [get_pins eco5_uskew_0/X] sg13g2_stdcell/sg13g2_buf_4 -new_cell_names eco6_uskew_0b -new_net_names eco6_uskew_net_0b
catch { set_cell_location -coordinates $loc0 [get_cells eco6_uskew_0b] }
insert_buffer [get_pins eco5_scdh_0/X]  sg13g2_stdcell/sg13g2_buf_4 -new_cell_names eco6_scdh_0b  -new_net_names eco6_scdh_net_0b
catch { set_cell_location -coordinates $loc0 [get_cells eco6_scdh_0b] }

# counter_lo (-0.03 ns left): upgrade eco5_uskew_1 buf_4 -> dlygate4sd1_1 (+0.10 ns; hold margin still >0.25 ns)
size_cell [get_cells eco5_uskew_1] sg13g2_stdcell/sg13g2_dlygate4sd1_1
size_cell [get_cells eco5_scdh_1]  sg13g2_stdcell/sg13g2_dlygate4sd1_1

legalize_placement
check_legality > "$D6/logs/legality.rpt"
catch { connect_pg_net -net VDD [get_pins -quiet -hierarchical */VDD] }
catch { connect_pg_net -net VSS [get_pins -quiet -hierarchical */VSS] }

set_attribute [get_layers {Metal1 Metal3 Metal5 TopMetal2}] routing_direction horizontal
set_attribute [get_layers {Metal2 Metal4 TopMetal1}]        routing_direction vertical
set_ignored_layers -min_routing_layer Metal1 -max_routing_layer Metal5

route_eco -open_net_driven true -max_detail_route_iterations 24
route_detail -incremental true -max_number_iterations 16
check_routes -open_net true -drc true -report_all_open_nets true > "$D6/logs/check_routes.rpt"

write_def -include_tech_via_definitions -via_as_fixed "$D6/routed.vias.def"
write_verilog -hierarchy all -exclude {leaf_module_declarations physical_only_cells pg_objects corner_cells filler_cells} "$D6/routed.clean.vg"
save_block -as croc_eco6_routed
puts "ECO6_ICC2_DONE"
exit 0
