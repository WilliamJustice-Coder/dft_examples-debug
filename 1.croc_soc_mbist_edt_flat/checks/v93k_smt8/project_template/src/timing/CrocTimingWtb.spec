import common.CrocSignalGroups;

/**
 * Wavetable matching Tessent STIL tset_gen_tp1:
 *   input_time_gen_0  : 01 { '0ns' D/U; }
 *   input_time_gen_1  : 01 { '0ns' D; '20ns' D/U; '30ns' D; }
 *   output_time_gen_0 : LHXT { '10ns' L/H/X/T; }
 *   output_time_gen_1 : LHXT { '29ns' L/H/X/T; }
 *   bidi_gpio         : LHXT { '0ns' Z; '10ns' L/H/X/T; } 01Z { '0ns' D/U/Z; }
 * Note: 'T' is mapped to r1:Z (tri-state/midband check) as a placeholder;
 *       verify against STILReader output and site SMT8 wavetable docs before comparing T symbols.
 */
spec CrocTimingWtb {
    setup digInOut input_time_gen_0 {
        wavetable wvt1 {
            xModes = 1 {
                0: d1:0;
                1: d1:1;
                N: d1:Z;
                Z: d1:Z;
            }
        }
    }

    setup digInOut input_time_gen_1 {
        wavetable wvt1 {
            xModes = 1 {
                0: d1:0;
                1: d1:0 d2:1 d3:0;
                N: d1:Z;
            }
        }
    }

    setup digInOut output_time_gen_0 {
        wavetable wvt1 {
            xModes = 1 {
                L: d1:Z r1:L;
                H: d1:Z r1:H;
                X: d1:Z r1:X;
                T: d1:Z r1:M;  // SMT8 Midband compare for high-Z/tristate (configure load/vt before real-silicon T checks)
            }
        }
    }

    setup digInOut output_time_gen_1 {
        wavetable wvt1 {
            xModes = 1 {
                L: d1:Z r1:L;
                H: d1:Z r1:H;
                X: d1:Z r1:X;
                T: d1:Z r1:M;  // SMT8 Midband compare for high-Z/tristate (configure load/vt before real-silicon T checks)
            }
        }
    }

    setup digInOut bidi_gpio {
        wavetable wvt1 {
            xModes = 1 {
                0: d1:0;
                1: d1:1;
                Z: d1:Z;
                L: d1:Z r1:L;
                H: d1:Z r1:H;
                X: d1:Z r1:X;
                T: d1:Z r1:M;  // SMT8 Midband compare for high-Z/tristate (configure load/vt before real-silicon T checks)
            }
        }
    }
}
