package tml;

import xoc.dta.TestMethod;

/**
 * Step-1 minimal TestMethod (no .pat required).
 * Confirms the SmarTest 8.7.4.1 project compiles and executes cleanly in NO_POWER_SAFE mode.
 */
public class CrocSmokeTest extends TestMethod {

    @Override
    public void execute() {
        println("================================================");
        println("Croc_DFT_V2 Step-1 Smoke Test: OK");
        println("Active sites: " + java.util.Arrays.toString(context.getActiveSites()));
        println("Next step: run CrocStuckDryRun / CrocStuck64DryRun");
        println("================================================");
    }
}
