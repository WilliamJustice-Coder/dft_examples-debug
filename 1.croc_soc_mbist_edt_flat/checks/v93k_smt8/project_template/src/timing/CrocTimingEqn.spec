import common.CrocSignalGroups;

/**
 * Nominal stuck-at STIL tset_gen_tp1 timing (Period = 40 ns)
 * WARNING: Nominal STIL relative edge times for OFFLINE bring-up only;
 *          NOT hardware PCB/loadboard timing margins.
 */
spec CrocTimingEqn {
    set tset_gen_tp1;

    var Time per;

    setup digInOut input_time_gen_0 {
        set timing tset_gen_tp1 {
            period = per;
            d1 = 0 ns;
        }
    }

    setup digInOut input_time_gen_1 {
        set timing tset_gen_tp1 {
            period = per;
            d1 = 0 ns;
            d2 = 20 ns;
            d3 = 30 ns;
        }
    }

    setup digInOut output_time_gen_0 {
        result.callPassFail.enabled = true;
        set timing tset_gen_tp1 {
            period = per;
            d1 = 0 ns;
            r1 = 10 ns;
        }
    }

    setup digInOut output_time_gen_1 {
        result.callPassFail.enabled = true;
        set timing tset_gen_tp1 {
            period = per;
            d1 = 0 ns;
            r1 = 29 ns;
        }
    }

    setup digInOut bidi_gpio {
        result.callPassFail.enabled = true;
        set timing tset_gen_tp1 {
            period = per;
            d1 = 0 ns;
            r1 = 10 ns;
        }
    }
}
