set tessent_edt_channel_in_ports_list  {unused3_i unused4_i unused5_i uart_rx_i fetch_en_i ref_clk_i}
set tessent_edt_channel_out_ports_list {unused4_o unused5_o unused6_o unused7_o unused2_o unused3_o}
foreach p [concat {jtag_tck_i} $tessent_edt_channel_in_ports_list $tessent_edt_channel_out_ports_list] {
    if {[sizeof_collection [get_ports -quiet $p]] != 1} {
        error "CROC_CONSTRAINT_FAIL: expected one top-level port named $p"
    }
}
if {[sizeof_collection [get_clocks -quiet jtag_tck_i]] == 0} {
    create_clock -name jtag_tck_i -period [expr {100.0 * $time_unit_multiplier}] [get_ports jtag_tck_i]
}
if {[sizeof_collection [get_clocks -quiet clk_i]] > 0 && [sizeof_collection [get_clocks -quiet jtag_tck_i]] > 0} {
    set_clock_groups -asynchronous -name croc_func_jtag_async \
        -group [get_clocks clk_i] \
        -group [get_clocks jtag_tck_i]
}
