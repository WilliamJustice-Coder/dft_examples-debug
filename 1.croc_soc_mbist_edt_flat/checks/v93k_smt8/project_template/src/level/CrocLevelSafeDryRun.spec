import common.CrocSignalGroups;

/**
 * STRICTLY NO_POWER_SAFE SPEC (FOR PATTERN/WAVEFORM DRY-RUN ONLY).
 * - Zero DPS power-supply card usage (avoids DPS power license checkout)
 * - ALL digital pins kept DISCONNECTED in safe mode (zero relay closure, zero drive to pins)
 * - Nominal levelSet_dryrun satisfies SmarTest 8 mandatory level assembly check.
 * - Because pins are disconnected and no DUT chip exists, FAIL/no-response is expected.
 */
spec CrocLevelSafeDryRun {
    set levelSet_dryrun;

    setup digInOut ALL_digital {
        disconnect = true;
        set level levelSet_dryrun {
            vil = 0.0 V;
            vih = 1.8 V;
            vol = 0.7 V;
            voh = 1.1 V;
        }
    }
}
