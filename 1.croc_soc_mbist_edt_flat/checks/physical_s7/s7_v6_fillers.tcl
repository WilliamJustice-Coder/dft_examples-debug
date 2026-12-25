set D   $::env(D)
set PDK $::env(PDK)
open_lib "$D/croc_s7_v3.nlib"
open_block croc_s7_v5_final

# Insert IHP SG13G2 standard-cell fillers (largest to smallest) to make NWell & PG rails continuous
create_stdcell_fillers -lib_cells { \
  sg13g2_stdcell/sg13g2_fill_8 \
  sg13g2_stdcell/sg13g2_fill_4 \
  sg13g2_stdcell/sg13g2_fill_2 \
  sg13g2_stdcell/sg13g2_fill_1 \
}

# Connect filler PG pins explicitly to VDD / VSS (avoids NDMUI-096 in multi-PG-domain designs)
set fcells [get_cells -quiet -filter {ref_name =~ sg13g2_fill_*}]
set vdd_pins [get_pins -quiet -of_objects $fcells -filter {name == VDD || name == VPWR}]
set vss_pins [get_pins -quiet -of_objects $fcells -filter {name == VSS || name == VGND}]
puts "FILL_VDD_PINS=[sizeof_collection $vdd_pins] FILL_VSS_PINS=[sizeof_collection $vss_pins]"
if {[sizeof_collection $vdd_pins] > 0} { connect_pg_net -net VDD $vdd_pins }
if {[sizeof_collection $vss_pins] > 0} { connect_pg_net -net VSS $vss_pins }

remove_stdcell_fillers_with_violation

check_routes -open_net true -drc true > "$D/logs/check_routes_v6.rpt"
check_lvs -max_errors 50 > "$D/logs/check_lvs_v6.rpt"
check_pg_connectivity > "$D/logs/check_pg_conn_v6.rpt"
check_pg_drc > "$D/logs/check_pg_drc_v6.rpt"

save_block -as croc_s7_v6_filled

set gds_libs [list \
  "$PDK/libs.ref/sg13g2_stdcell/gds/sg13g2_stdcell.gds" \
  "$PDK/libs.ref/sg13g2_io/gds/sg13g2_io.gds" \
  "$PDK/libs.ref/sg13g2_sram/gds/RM_IHPSG13_1P_256x64_c2_bm_bist.gds" \
]

write_gds \
  -layer_map "$D/sg13g2_icc2_native.map" \
  -layer_map_format icc2 \
  -units 1000 \
  -output_pin all \
  -merge_files $gds_libs \
  -hierarchy all \
  -long_names \
  "$D/croc_chip_v7.gds"

puts "FILLER_COUNT=[sizeof_collection [get_cells -quiet -filter {ref_name =~ sg13g2_fill_*}]]"
puts "GDS_V7_OK BYTES=[file size "$D/croc_chip_v7.gds"]"
exit
