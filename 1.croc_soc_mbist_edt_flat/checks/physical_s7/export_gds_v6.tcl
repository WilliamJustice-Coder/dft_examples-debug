set D   $::env(D)
set PDK $::env(PDK)
open_lib "$D/croc_s7_v3.nlib"
open_block croc_s7_v5_final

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
  "$D/croc_chip_v6.gds"

puts "GDS_V6_OK BYTES=[file size "$D/croc_chip_v6.gds"]"
exit
