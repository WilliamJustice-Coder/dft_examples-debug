package tml;

import xoc.dta.TestMethod;
import xoc.dta.datatypes.MultiSiteBoolean;
import xoc.dta.measurement.IMeasurement;
import xoc.dta.testdescriptor.IFunctionalTestDescriptor;

/**
 * NO_POWER_SAFE dry-run test method for Croc stuck-at patterns (63 digital pins, zero DPS rails).
 * Notice: NO DUT chip and NO power applied; FAIL/no-response is expected when executed disconnected.
 * Purpose: prove SmarTest 8.7.4.1 compiles, binds, loads, and executes the .pat sequence cleanly.
 */
public class CrocDryRunTest extends TestMethod {

    public IMeasurement measurement;

    public IFunctionalTestDescriptor testDescriptor;

    @Override
    public void execute() {
        println("============================================================");
        println("Croc_DFT_V2 NO_POWER_SAFE Dry-Run (NO CHIP, NO POWER FORCE)");
        println("Active sites: " + java.util.Arrays.toString(context.getActiveSites()));
        println("============================================================");
        if (measurement != null) {
            measurement.execute();
            MultiSiteBoolean pf = measurement.hasPassed();
            for (int site : context.getActiveSites()) {
                println("Site " + site + " dry-run raw status (NO DUT, disconnected): " + pf.get(site));
            }
            if (testDescriptor != null) {
                testDescriptor.evaluate(pf, measurement);
            }
        }
    }
}
