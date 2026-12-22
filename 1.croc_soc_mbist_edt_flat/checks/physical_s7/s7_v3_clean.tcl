set D   $::env(D)
set PDK $::env(PDK)
open_lib "$D/croc_s7_v3.nlib"
open_block croc_eco6_routed

set fh [open "$D/para_nets_all.txt" r]
set net_names {}
while {[gets $fh line] >= 0} {
  set line [string trim $line]
  if {$line ne ""} { lappend net_names $line }
}
close $fh
set para_nets [get_nets -quiet $net_names]
puts "V3_PARA_NETS=[sizeof_collection $para_nets]"

# Route the 84 PARA-006 nets cleanly WITHOUT locking neighbors (so local detours prevent Metal2 shorts!)
set_app_options -name route.common.connect_within_pins_by_layer_name -value {{Metal1 via_wire_standard_cell_pins}}
set_app_options -name route.detail.drc_convergence_effort_level -value high
remove_routes -nets $para_nets -detail_route
route_eco -nets $para_nets -open_net_driven true -reroute modified_nets_only -max_detail_route_iterations 30
reset_app_options route.common.connect_within_pins_by_layer_name

# Clean up any residual local DRCs with nothing locked
route_detail -incremental true -max_number_iterations 20

# Add gap-only + corner-only TopMetal1 IO PG rings (0 pad OBS overlap, 0 core PDN conflict!)
source "$D/add_gap_pg_rings.tcl"
foreach {pnet coord} {IOVSS {{20.0 20.0} {40.0 40.0}} IOVDD {{78.0 78.0} {98.0 98.0}}} {
  if {[sizeof_collection [get_ports -quiet $pnet]] == 0} {
    create_port -direction inout -port_type [expr {$pnet eq "IOVDD" ? "power" : "ground"}] $pnet
    connect_net [get_nets $pnet] [get_ports $pnet]
  }
  create_terminal -port [get_ports $pnet] -layer TopMetal1 -boundary $coord
}

# Full ICC2 Physical Verification Suite
check_routes -open_net true -drc true > "$D/logs/check_routes_v3.rpt"
check_lvs -max_errors 50 > "$D/logs/check_lvs_v3.rpt"
check_pg_connectivity > "$D/logs/check_pg_conn_v3.rpt"
check_pg_drc > "$D/logs/check_pg_drc_v3.rpt"

save_block -as croc_s7_v3_final

write_verilog -exclude {scalar_wire_declarations leaf_module_declarations pg_objects end_cap_cells well_tap_cells filler_cells pad_spacer_cells physical_only_cells cover_cells} "$D/routed.clean.vg"
write_def -include_tech_via_definitions -via_as_fixed "$D/routed.vias.def"

set gds_libs [list \
  "$PDK/libs.ref/sg13g2_stdcell/gds/sg13g2_stdcell.gds" \
  "$PDK/libs.ref/sg13g2_io/gds/sg13g2_io.gds" \
  "$PDK/libs.ref/sg13g2_sram/gds/RM_IHPSG13_1P_256x64_c2_bm_bist.gds" \
]
write_gds -layer_map "$D/sg13g2_icc2.map" -merge_files $gds_libs -hierarchy all -long_names "$D/croc_chip.gds"
puts "GDS_V3_OK BYTES=[file size "$D/croc_chip.gds"]"
puts "S7_V3_ICC2_DONE"
exit
