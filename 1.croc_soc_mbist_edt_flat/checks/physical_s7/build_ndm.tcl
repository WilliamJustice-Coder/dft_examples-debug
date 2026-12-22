set sh_continue_on_error false
set PDK "$::env(TECH)"
set TF  "$::env(D)/sg13g2_s6.tf"
set OUT "$::env(D)/ndm"
proc mk {nm db lef tf out} {
  create_workspace -flow normal -technology $tf $nm
  read_db $db
  read_lef $lef
  check_workspace -allow_missing
  commit_workspace -force -output "$out/$nm.ndm"
  remove_workspace
}
mk sg13g2_stdcell "$PDK/synopsys/ihp-sg13g2_stdcell.db" "$PDK/ihp-sg13g2/libs.ref/sg13g2_stdcell/lef/sg13g2_stdcell.lef" $TF $OUT
mk sg13g2_io      "$PDK/synopsys/ihp-sg13g2_io.db"      "$PDK/ihp-sg13g2/libs.ref/sg13g2_io/lef/sg13g2_io.lef"           $TF $OUT
mk sg13g2_sram    "$PDK/synopsys/RM_IHPSG13_1P_256x64_c2_bm_bist.db" "$PDK/ihp-sg13g2/libs.ref/sg13g2_sram/lef/RM_IHPSG13_1P_256x64_c2_bm_bist.lef" $TF $OUT
puts "STEP2_NDM_OK"
exit 0
