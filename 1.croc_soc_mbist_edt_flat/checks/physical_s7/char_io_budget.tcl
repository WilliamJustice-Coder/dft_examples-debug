set sh_continue_on_error false
set D6 $::env(D6)
set S7 $::env(S7)
set S2 $::env(S2)
set ex "$S2/1.croc_soc_mbist_edt_flat"
set lib "$ex/../tech/synopsys"
set design "$ex/tsdb_outdir/dft_inserted_designs/croc_chip_rtl2.dft_inserted_design"

set_app_var search_path [list . $lib]
set_app_var link_path [list * sg13g2_stdcell_typ_1p20V_25C.db ihp-sg13g2_io.db RM_IHPSG13_1P_256x64_c2_bm_bist.db]

read_verilog "$D6/routed.clean.vg"
if {![link_design croc_chip]} { error "link_design failed" }
source "$design/croc_chip.sdc"
tessent_set_default_variables
tessent_create_functional_clocks
source "$ex/checks/timing/croc_test_clocks.tcl"
tessent_constrain_croc_chip_non_modal
read_parasitics -format spef "$D6/routed.spef"
set_propagated_clock [all_clocks]
update_timing -full

redirect "$S7/io_budget/baseline_check_timing.rpt" { check_timing -verbose }

# Define ref_clk_i clock (32.768 kHz = 30517.578 ns in Croc SoC, or check if already clocked)

set clk_ports [list clk_i jtag_tck_i tck_p unused2_i]
set jtag_ports [list jtag_tms_i jtag_tdi_i jtag_trst_ni jtag_tdo_o]
set tap_ports  [list tms_p tdi_p trst_p tdo_p]
set edt_in_ports [list unused0_i unused1_i unused3_i unused4_i unused5_i]
set edt_out_ports [list unused4_o unused5_o unused6_o]

set all_in  [get_ports -filter "direction == in || direction == inout"]
set all_out [get_ports -filter "direction == out || direction == inout"]

# Probe ONLY unconstrained ports with 0.0 ns reference delay against their functional clock
# (Leave already-constrained TAP / EDT ports untouched!)
foreach_in_collection p $all_in {
  set pn [get_object_name $p]
  if {[lsearch -exact $clk_ports $pn] >= 0} { continue }
  if {[lsearch -exact $tap_ports $pn] >= 0} { continue }
  if {[lsearch -exact $edt_in_ports $pn] >= 0} { continue }
  if {[lsearch -exact $jtag_ports $pn] >= 0} {
    set_input_delay 0.0 -clock jtag_tck_i $p
  } else {
    set_input_delay 0.0 -clock clk_i $p
  }
}

foreach_in_collection p $all_out {
  set pn [get_object_name $p]
  if {[lsearch -exact $clk_ports $pn] >= 0} { continue }
  if {[lsearch -exact $tap_ports $pn] >= 0} { continue }
  if {[lsearch -exact $edt_out_ports $pn] >= 0} { continue }
  if {[lsearch -exact $jtag_ports $pn] >= 0} {
    set_output_delay 0.0 -clock jtag_tck_i $p
  } else {
    set_output_delay 0.0 -clock clk_i $p
  }
}

update_timing -full
redirect "$S7/io_budget/probed_check_timing.rpt" { check_timing -verbose }

set fh [open "$S7/io_budget/io_budget_table.csv" w]
puts $fh "port,direction,clock,period_ns,max_path_found,avail_setup_at_0_ns,chip_internal_max_ns,safe_board_max_0p5gb_ns,min_path_found,hold_slack_at_0_ns,min_board_hold_req_ns,endpoint_or_startpoint"

foreach_in_collection p $all_in {
  set pn [get_object_name $p]
  if {[lsearch -exact $clk_ports $pn] >= 0} { continue }
  if {[lsearch -exact $tap_ports $pn] >= 0} { continue }
  if {[lsearch -exact $edt_in_ports $pn] >= 0} { continue }
  if {[lsearch -exact $jtag_ports $pn] >= 0} {
    set c "jtag_tck_i"; set per 100.0
  } else {
    set c "clk_i"; set per 10.0
  }
  set pmax [get_timing_paths -from $p -delay_type max -max_paths 1]
  set pmin [get_timing_paths -from $p -delay_type min -max_paths 1]
  if {[sizeof_collection $pmax] > 0} {
    set smax [get_attribute $pmax slack]
    set ep [get_object_name [get_attribute $pmax endpoint]]
    set int_max [format "%.4f" [expr {$per - $smax}]]
    set bdg_max [format "%.4f" [expr {$smax - 0.5}]]
    set smax_f  [format "%.4f" $smax]
    set mf 1
  } else {
    set smax_f "NA"; set ep "ASYNC_OR_CONST"; set int_max "NA"; set bdg_max "NA"; set mf 0
  }
  if {[sizeof_collection $pmin] > 0} {
    set smin [get_attribute $pmin slack]
    set smin_f [format "%.4f" $smin]
    set hreq [format "%.4f" [expr {$smin < 0 ? -$smin : 0.0}]]
    set nf 1
  } else {
    set smin_f "NA"; set hreq "NA"; set nf 0
  }
  puts $fh "$pn,in,$c,$per,$mf,$smax_f,$int_max,$bdg_max,$nf,$smin_f,$hreq,$ep"
}

foreach_in_collection p $all_out {
  set pn [get_object_name $p]
  if {[lsearch -exact $clk_ports $pn] >= 0} { continue }
  if {[lsearch -exact $tap_ports $pn] >= 0} { continue }
  if {[lsearch -exact $edt_out_ports $pn] >= 0} { continue }
  if {[lsearch -exact $jtag_ports $pn] >= 0} {
    set c "jtag_tck_i"; set per 100.0
  } else {
    set c "clk_i"; set per 10.0
  }
  set pmax [get_timing_paths -to $p -delay_type max -max_paths 1]
  set pmin [get_timing_paths -to $p -delay_type min -max_paths 1]
  if {[sizeof_collection $pmax] > 0} {
    set smax [get_attribute $pmax slack]
    set sp [get_object_name [get_attribute $pmax startpoint]]
    set int_max [format "%.4f" [expr {$per - $smax}]]
    set bdg_max [format "%.4f" [expr {$smax - 0.5}]]
    set smax_f  [format "%.4f" $smax]
    set mf 1
  } else {
    set smax_f "NA"; set sp "ASYNC_OR_CONST"; set int_max "NA"; set bdg_max "NA"; set mf 0
  }
  if {[sizeof_collection $pmin] > 0} {
    set smin [get_attribute $pmin slack]
    set smin_f [format "%.4f" $smin]
    set hreq [format "%.4f" $smin]
    set nf 1
  } else {
    set smin_f "NA"; set hreq "NA"; set nf 0
  }
  puts $fh "$pn,out,$c,$per,$mf,$smax_f,$int_max,$bdg_max,$nf,$smin_f,$hreq,$sp"
}
close $fh
puts "IO_CHAR_DONE"
exit
