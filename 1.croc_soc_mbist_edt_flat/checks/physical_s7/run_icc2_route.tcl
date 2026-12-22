set sh_continue_on_error false
set_host_options -max_cores 6
set D "$::env(D)"
if {[file exists "$D/croc_s6.nlib"]} { file delete -force "$D/croc_s6.nlib" }
create_lib "$D/croc_s6.nlib" -technology "$D/sg13g2_s6.tf" -ref_libs [list \
  "$D/ndm/sg13g2_stdcell.ndm" "$D/ndm/sg13g2_io.ndm" "$D/ndm/sg13g2_sram.ndm"]

read_verilog -top croc_chip "$D/pre_route.vg"
link_block
read_def -traverse_physical_hierarchy -add_def_only_objects {cells ports nets} "$D/pre_route.def"

set_attribute [get_layers {Metal1 Metal3 Metal5 TopMetal2}] routing_direction horizontal
set_attribute [get_layers {Metal2 Metal4 TopMetal1}]        routing_direction vertical
set_ignored_layers -min_routing_layer Metal1 -max_routing_layer Metal5

check_legality > "$D/logs/legality.rpt"
check_design -checks pre_route_stage > "$D/logs/pre_route.rpt"

route_auto -max_detail_route_iterations 24
check_routes -open_net true -drc true -report_all_open_nets true > "$D/logs/check_routes.rpt"

write_def -include_tech_via_definitions -via_as_fixed "$D/routed.vias.def"
write_verilog -hierarchy all -exclude {leaf_module_declarations physical_only_cells pg_objects corner_cells filler_cells} "$D/routed.clean.vg"
save_block -as croc_s6_routed
puts "STEP3_ICC2_ROUTE_DONE"
exit 0
