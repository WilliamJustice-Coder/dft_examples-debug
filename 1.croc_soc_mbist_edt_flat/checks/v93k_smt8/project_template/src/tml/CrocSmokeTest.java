package tml;

import xoc.dta.TestMethod;

/**
 * Step-1 minimal TestMethod (no .pat required).
 * Confirms the SmarTest 8.7.4.1 project compiles and executes cleanly in Offline mode.
 */
public class CrocSmokeTest extends TestMethod {

    @Override
    public void execute() {
        println("================================================");
        println("Croc_DFT_Offline Step-1 Smoke Test: OK");
        println("Active sites: " + java.util.Arrays.toString(context.getActiveSites()));
        println("Next step: import stil/croc_chip_stuck.stil");
        println("================================================");
    }
}
