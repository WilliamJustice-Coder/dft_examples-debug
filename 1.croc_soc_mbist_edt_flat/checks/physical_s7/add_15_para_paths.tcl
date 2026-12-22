# 13 edge-kissing Via1 -> Metal1 pin center paths (width 0.16 um, exact 5nm grid)
create_shape -shape_type path -layer Metal1 -width 0.16 -net {i_croc_soc/i_croc/i_timer/s_timer_val_hi[17]} -path {{948.480 1425.900} {948.920 1425.900}}
create_shape -shape_type path -layer Metal1 -width 0.16 -net {i_croc_soc/i_croc/i_timer/s_timer_val_hi[7]} -path {{1005.120 1348.620} {1005.560 1348.620}}
create_shape -shape_type path -layer Metal1 -width 0.16 -net {i_croc_soc/i_croc/i_timer/s_timer_val_lo[14]} -path {{975.840 1325.940} {976.280 1325.940}}
create_shape -shape_type path -layer Metal1 -width 0.16 -net {croc_chip_rtl2_tessent_edt_c1_inst/masks_for_compactor_0[16]} -path {{1369.440 1100.820} {1369.885 1100.820}}
create_shape -shape_type path -layer Metal1 -width 0.16 -net {i_croc_soc/i_croc/i_core_wrap/i_ibex/id_stage_i/n29} -path {{1679.520 1289.820} {1679.960 1289.820}}
create_shape -shape_type path -layer Metal1 -width 0.16 -net {i_croc_soc/i_croc/gen_sram_bank[1].i_sram/gen_512x32xBx1.A_BIST_DIN[12]} -path {{1356.000 1992.900} {1356.440 1992.900}}
create_shape -shape_type path -layer Metal1 -width 0.16 -net {i_croc_soc/i_croc/gen_sram_bank[1].i_sram/gen_512x32xBx1.A_BIST_DIN[0]} -path {{1309.920 1976.100} {1310.365 1976.100}}
create_shape -shape_type path -layer Metal1 -width 0.16 -net {i_croc_soc/i_croc/gen_sram_bank[1].i_sram/gen_512x32xBx1.A_BIST_DIN[39]} -path {{1768.320 1998.780} {1768.760 1998.780}}
create_shape -shape_type path -layer Metal1 -width 0.16 -net {i_croc_soc/i_croc/i_main_xbar/gen_demux[3].i_demux/n376} -path {{1420.320 1522.500} {1420.760 1522.500}}
create_shape -shape_type path -layer Metal1 -width 0.16 -net {i_croc_soc/i_croc/i_periph_err/i_id_fifo/n10} -path {{1218.240 1403.220} {1218.680 1403.220}}
create_shape -shape_type path -layer Metal1 -width 0.16 -net {i_croc_soc/i_croc/i_dm_top/i_dm_top/i_dm_mem/n69} -path {{1220.640 1554.420} {1221.080 1554.420}}
create_shape -shape_type path -layer Metal1 -width 0.16 -net {i_croc_soc/i_croc/i_dm_top/i_dm_top/i_dm_mem/n559} -path {{1205.280 1545.180} {1205.720 1545.180}}
create_shape -shape_type path -layer Metal1 -width 0.16 -net {i_croc_soc/i_croc/i_uart/i_apb_uart/UART_TXFF/n416} -path {{764.160 919.380} {764.600 919.380}}

# 2 jogged-corner Metal2 centerline bridges (width 0.20 um) connecting Via1_XY directly to adjacent Metal2 track
create_shape -shape_type path -layer Metal2 -width 0.20 -net {i_croc_soc/i_croc/i_core_wrap/i_ibex/cs_registers_i/n424} -path {{1585.720 1094.100} {1585.920 1094.100}}
create_shape -shape_type path -layer Metal2 -width 0.20 -net {i_croc_soc/i_croc/i_uart/i_apb_uart/UART_TXFF/n477} -path {{873.120 1031.275} {873.120 1031.520}}
puts "PATHS_15_CREATED_OK"
