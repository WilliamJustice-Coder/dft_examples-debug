/**
 * Croc SoC Example 1 - Signal Groups (matches stuck-at STIL 63 pins verbatim)
 */
spec CrocSignalGroups {
    group input_time_gen_0 =
        clk_i +
        rst_ni +
        ref_clk_i +
        jtag_tck_i +
        jtag_trst_ni +
        jtag_tms_i +
        jtag_tdi_i +
        uart_rx_i +
        fetch_en_i +
        unused0_i +
        unused1_i +
        unused3_i +
        unused4_i +
        unused5_i +
        tms_p +
        trst_p +
        tdi_p;

    group input_time_gen_1 =
        unused2_i +
        tck_p;

    group output_time_gen_0 =
        jtag_tdo_o +
        uart_tx_o +
        status_o +
        unused0_o +
        unused1_o +
        unused2_o +
        unused3_o +
        unused4_o +
        unused5_o +
        unused6_o +
        unused7_o;

    group output_time_gen_1 =
        tdo_p;

    group bidi_gpio =
        gpio0_io +
        gpio1_io +
        gpio2_io +
        gpio3_io +
        gpio4_io +
        gpio5_io +
        gpio6_io +
        gpio7_io +
        gpio8_io +
        gpio9_io +
        gpio10_io +
        gpio11_io +
        gpio12_io +
        gpio13_io +
        gpio14_io +
        gpio15_io +
        gpio16_io +
        gpio17_io +
        gpio18_io +
        gpio19_io +
        gpio20_io +
        gpio21_io +
        gpio22_io +
        gpio23_io +
        gpio24_io +
        gpio25_io +
        gpio26_io +
        gpio27_io +
        gpio28_io +
        gpio29_io +
        gpio30_io +
        gpio31_io;

    group all_inputs = input_time_gen_0 + input_time_gen_1;
    group all_outputs = output_time_gen_0 + output_time_gen_1;
    group ALL_digital = all_inputs + all_outputs + bidi_gpio;
}
