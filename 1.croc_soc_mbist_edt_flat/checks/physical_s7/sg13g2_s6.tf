Technology {
    name = "ihp_sg13g2_s6"
    dielectric = 4.1
    unitTimeName = "ns"
    timePrecision = 1000
    unitLengthName = "micron"
    lengthPrecision = 1000
    gridResolution = 5
    unitVoltageName = "V"
    voltagePrecision = 1000000
    unitCurrentName = "mA"
    currentPrecision = 1000000
    unitPowerName = "mW"
    powerPrecision = 1000000
    unitResistanceName = "kOhm"
    resistancePrecision = 10000000
    unitCapacitanceName = "pf"
    capacitancePrecision = 10000000
    unitInductanceName = "nh"
    inductancePrecision = 100
}
Tile "CoreSite" { width = 0.48 height = 3.78 }

Layer "Cont" { layerNumber = 1 maskName = "polyCont" minWidth = 0.1600 minSpacing = 0.1800 unitMinResistance = 0.0220000 unitNomResistance = 0.0220000 unitMaxResistance = 0.0220000 }
Layer "Metal1" { layerNumber = 2 maskName = "metal1" pitch = 0.4200 defaultWidth = 0.1600 minWidth = 0.1600 minSpacing = 0.1800 maxWidth = 30.0000 minArea = 0.0900 unitTileName = "CoreSite" routingDirection = horizontal unitMinResistance = 0.0001350 unitNomResistance = 0.0001350 unitMaxResistance = 0.0001350 unitMinCapacitance = 0.00003490 unitNomCapacitance = 0.00003490 unitMaxCapacitance = 0.00003490 }
Layer "Via1" { layerNumber = 3 maskName = "via1" minWidth = 0.1900 minSpacing = 0.2200 unitMinResistance = 0.0200000 unitNomResistance = 0.0200000 unitMaxResistance = 0.0200000 }
Layer "Metal2" { layerNumber = 4 maskName = "metal2" pitch = 0.4800 defaultWidth = 0.2000 minWidth = 0.2000 minSpacing = 0.2100 maxWidth = 30.0000 minArea = 0.1440 unitTileName = "CoreSite" routingDirection = vertical unitMinResistance = 0.0001030 unitNomResistance = 0.0001030 unitMaxResistance = 0.0001030 unitMinCapacitance = 0.00001810 unitNomCapacitance = 0.00001810 unitMaxCapacitance = 0.00001810 }
Layer "Via2" { layerNumber = 5 maskName = "via2" minWidth = 0.1900 minSpacing = 0.2200 unitMinResistance = 0.0200000 unitNomResistance = 0.0200000 unitMaxResistance = 0.0200000 }
Layer "Metal3" { layerNumber = 6 maskName = "metal3" pitch = 0.4200 defaultWidth = 0.2000 minWidth = 0.2000 minSpacing = 0.2100 minArea = 0.1440 unitTileName = "CoreSite" routingDirection = horizontal unitMinResistance = 0.0001030 unitNomResistance = 0.0001030 unitMaxResistance = 0.0001030 unitMinCapacitance = 0.00001200 unitNomCapacitance = 0.00001200 unitMaxCapacitance = 0.00001200 }
Layer "Via3" { layerNumber = 7 maskName = "via3" minWidth = 0.1900 minSpacing = 0.2200 unitMinResistance = 0.0200000 unitNomResistance = 0.0200000 unitMaxResistance = 0.0200000 }
Layer "Metal4" { layerNumber = 8 maskName = "metal4" pitch = 0.4800 defaultWidth = 0.2000 minWidth = 0.2000 minSpacing = 0.2100 minArea = 0.1440 unitTileName = "CoreSite" routingDirection = vertical unitMinResistance = 0.0001030 unitNomResistance = 0.0001030 unitMaxResistance = 0.0001030 unitMinCapacitance = 0.00000894 unitNomCapacitance = 0.00000894 unitMaxCapacitance = 0.00000894 }
Layer "Via4" { layerNumber = 9 maskName = "via4" minWidth = 0.1900 minSpacing = 0.2200 unitMinResistance = 0.0200000 unitNomResistance = 0.0200000 unitMaxResistance = 0.0200000 }
Layer "Metal5" { layerNumber = 10 maskName = "metal5" pitch = 0.4200 defaultWidth = 0.2000 minWidth = 0.2000 minSpacing = 0.2100 minArea = 0.1440 unitTileName = "CoreSite" routingDirection = horizontal unitMinResistance = 0.0001030 unitNomResistance = 0.0001030 unitMaxResistance = 0.0001030 unitMinCapacitance = 0.00000713 unitNomCapacitance = 0.00000713 unitMaxCapacitance = 0.00000713 }
Layer "TopVia1" { layerNumber = 11 maskName = "via5" minWidth = 0.4200 minSpacing = 0.4200 unitMinResistance = 0.0040000 unitNomResistance = 0.0040000 unitMaxResistance = 0.0040000 }
Layer "TopMetal1" { layerNumber = 12 maskName = "metal6" pitch = 3.3600 defaultWidth = 1.6400 minWidth = 1.6400 minSpacing = 1.6400 unitTileName = "CoreSite" routingDirection = vertical unitMinResistance = 0.0000210 unitNomResistance = 0.0000210 unitMaxResistance = 0.0000210 unitMinCapacitance = 0.00000564 unitNomCapacitance = 0.00000564 unitMaxCapacitance = 0.00000564 }
Layer "TopVia2" { layerNumber = 13 maskName = "via6" minWidth = 0.9000 minSpacing = 1.0600 unitMinResistance = 0.0022000 unitNomResistance = 0.0022000 unitMaxResistance = 0.0022000 }
Layer "TopMetal2" { layerNumber = 14 maskName = "metal7" pitch = 4.0000 defaultWidth = 2.0000 minWidth = 2.0000 minSpacing = 2.0000 unitTileName = "CoreSite" routingDirection = horizontal unitMinResistance = 0.0000145 unitNomResistance = 0.0000145 unitMaxResistance = 0.0000145 unitMinCapacitance = 0.00000323 unitNomCapacitance = 0.00000323 unitMaxCapacitance = 0.00000323 }

ContactCode "Via1_XY" { contactCodeNumber = 1 cutLayer = "Via1" lowerLayer = "Metal1" upperLayer = "Metal2" isDefaultContact = 1 cutWidth = 0.1900 cutHeight = 0.1900 lowerLayerEncWidth = 0.0500 lowerLayerEncHeight = 0.0100 upperLayerEncWidth = 0.0050 upperLayerEncHeight = 0.0500 minCutSpacing = 0.2200 unitMinResistance = 0.020000 unitNomResistance = 0.020000 unitMaxResistance = 0.020000 }
ContactCode "Via1_YX" { contactCodeNumber = 2 cutLayer = "Via1" lowerLayer = "Metal1" upperLayer = "Metal2" isDefaultContact = 1 cutWidth = 0.1900 cutHeight = 0.1900 lowerLayerEncWidth = 0.0100 lowerLayerEncHeight = 0.0500 upperLayerEncWidth = 0.0500 upperLayerEncHeight = 0.0050 minCutSpacing = 0.2200 unitMinResistance = 0.020000 unitNomResistance = 0.020000 unitMaxResistance = 0.020000 }
ContactCode "Via1_XX" { contactCodeNumber = 3 cutLayer = "Via1" lowerLayer = "Metal1" upperLayer = "Metal2" isDefaultContact = 1 cutWidth = 0.1900 cutHeight = 0.1900 lowerLayerEncWidth = 0.0500 lowerLayerEncHeight = 0.0100 upperLayerEncWidth = 0.0500 upperLayerEncHeight = 0.0050 minCutSpacing = 0.2200 unitMinResistance = 0.020000 unitNomResistance = 0.020000 unitMaxResistance = 0.020000 }
ContactCode "Via1_YY" { contactCodeNumber = 4 cutLayer = "Via1" lowerLayer = "Metal1" upperLayer = "Metal2" isDefaultContact = 1 cutWidth = 0.1900 cutHeight = 0.1900 lowerLayerEncWidth = 0.0100 lowerLayerEncHeight = 0.0500 upperLayerEncWidth = 0.0050 upperLayerEncHeight = 0.0500 minCutSpacing = 0.2200 unitMinResistance = 0.020000 unitNomResistance = 0.020000 unitMaxResistance = 0.020000 }

ContactCode "Via2_YX" { contactCodeNumber = 5 cutLayer = "Via2" lowerLayer = "Metal2" upperLayer = "Metal3" isDefaultContact = 1 cutWidth = 0.1900 cutHeight = 0.1900 lowerLayerEncWidth = 0.0050 lowerLayerEncHeight = 0.0500 upperLayerEncWidth = 0.0500 upperLayerEncHeight = 0.0050 minCutSpacing = 0.2200 unitMinResistance = 0.020000 unitNomResistance = 0.020000 unitMaxResistance = 0.020000 }
ContactCode "Via2_XY" { contactCodeNumber = 6 cutLayer = "Via2" lowerLayer = "Metal2" upperLayer = "Metal3" isDefaultContact = 1 cutWidth = 0.1900 cutHeight = 0.1900 lowerLayerEncWidth = 0.0500 lowerLayerEncHeight = 0.0050 upperLayerEncWidth = 0.0050 upperLayerEncHeight = 0.0500 minCutSpacing = 0.2200 unitMinResistance = 0.020000 unitNomResistance = 0.020000 unitMaxResistance = 0.020000 }
ContactCode "Via2_XX" { contactCodeNumber = 7 cutLayer = "Via2" lowerLayer = "Metal2" upperLayer = "Metal3" isDefaultContact = 1 cutWidth = 0.1900 cutHeight = 0.1900 lowerLayerEncWidth = 0.0500 lowerLayerEncHeight = 0.0050 upperLayerEncWidth = 0.0500 upperLayerEncHeight = 0.0050 minCutSpacing = 0.2200 unitMinResistance = 0.020000 unitNomResistance = 0.020000 unitMaxResistance = 0.020000 }
ContactCode "Via2_YY" { contactCodeNumber = 8 cutLayer = "Via2" lowerLayer = "Metal2" upperLayer = "Metal3" isDefaultContact = 1 cutWidth = 0.1900 cutHeight = 0.1900 lowerLayerEncWidth = 0.0050 lowerLayerEncHeight = 0.0500 upperLayerEncWidth = 0.0050 upperLayerEncHeight = 0.0500 minCutSpacing = 0.2200 unitMinResistance = 0.020000 unitNomResistance = 0.020000 unitMaxResistance = 0.020000 }

ContactCode "Via3_XY" { contactCodeNumber = 9 cutLayer = "Via3" lowerLayer = "Metal3" upperLayer = "Metal4" isDefaultContact = 1 cutWidth = 0.1900 cutHeight = 0.1900 lowerLayerEncWidth = 0.0500 lowerLayerEncHeight = 0.0050 upperLayerEncWidth = 0.0050 upperLayerEncHeight = 0.0500 minCutSpacing = 0.2200 unitMinResistance = 0.020000 unitNomResistance = 0.020000 unitMaxResistance = 0.020000 }
ContactCode "Via3_YX" { contactCodeNumber = 10 cutLayer = "Via3" lowerLayer = "Metal3" upperLayer = "Metal4" isDefaultContact = 1 cutWidth = 0.1900 cutHeight = 0.1900 lowerLayerEncWidth = 0.0050 lowerLayerEncHeight = 0.0500 upperLayerEncWidth = 0.0500 upperLayerEncHeight = 0.0050 minCutSpacing = 0.2200 unitMinResistance = 0.020000 unitNomResistance = 0.020000 unitMaxResistance = 0.020000 }
ContactCode "Via3_XX" { contactCodeNumber = 11 cutLayer = "Via3" lowerLayer = "Metal3" upperLayer = "Metal4" isDefaultContact = 1 cutWidth = 0.1900 cutHeight = 0.1900 lowerLayerEncWidth = 0.0500 lowerLayerEncHeight = 0.0050 upperLayerEncWidth = 0.0500 upperLayerEncHeight = 0.0050 minCutSpacing = 0.2200 unitMinResistance = 0.020000 unitNomResistance = 0.020000 unitMaxResistance = 0.020000 }
ContactCode "Via3_YY" { contactCodeNumber = 12 cutLayer = "Via3" lowerLayer = "Metal3" upperLayer = "Metal4" isDefaultContact = 1 cutWidth = 0.1900 cutHeight = 0.1900 lowerLayerEncWidth = 0.0050 lowerLayerEncHeight = 0.0500 upperLayerEncWidth = 0.0050 upperLayerEncHeight = 0.0500 minCutSpacing = 0.2200 unitMinResistance = 0.020000 unitNomResistance = 0.020000 unitMaxResistance = 0.020000 }

ContactCode "Via4_YX" { contactCodeNumber = 13 cutLayer = "Via4" lowerLayer = "Metal4" upperLayer = "Metal5" isDefaultContact = 1 cutWidth = 0.1900 cutHeight = 0.1900 lowerLayerEncWidth = 0.0050 lowerLayerEncHeight = 0.0500 upperLayerEncWidth = 0.0500 upperLayerEncHeight = 0.0050 minCutSpacing = 0.2200 unitMinResistance = 0.020000 unitNomResistance = 0.020000 unitMaxResistance = 0.020000 }
ContactCode "Via4_XY" { contactCodeNumber = 14 cutLayer = "Via4" lowerLayer = "Metal4" upperLayer = "Metal5" isDefaultContact = 1 cutWidth = 0.1900 cutHeight = 0.1900 lowerLayerEncWidth = 0.0500 lowerLayerEncHeight = 0.0050 upperLayerEncWidth = 0.0050 upperLayerEncHeight = 0.0500 minCutSpacing = 0.2200 unitMinResistance = 0.020000 unitNomResistance = 0.020000 unitMaxResistance = 0.020000 }
ContactCode "Via4_XX" { contactCodeNumber = 15 cutLayer = "Via4" lowerLayer = "Metal4" upperLayer = "Metal5" isDefaultContact = 1 cutWidth = 0.1900 cutHeight = 0.1900 lowerLayerEncWidth = 0.0500 lowerLayerEncHeight = 0.0050 upperLayerEncWidth = 0.0500 upperLayerEncHeight = 0.0050 minCutSpacing = 0.2200 unitMinResistance = 0.020000 unitNomResistance = 0.020000 unitMaxResistance = 0.020000 }
ContactCode "Via4_YY" { contactCodeNumber = 16 cutLayer = "Via4" lowerLayer = "Metal4" upperLayer = "Metal5" isDefaultContact = 1 cutWidth = 0.1900 cutHeight = 0.1900 lowerLayerEncWidth = 0.0050 lowerLayerEncHeight = 0.0500 upperLayerEncWidth = 0.0050 upperLayerEncHeight = 0.0500 minCutSpacing = 0.2200 unitMinResistance = 0.020000 unitNomResistance = 0.020000 unitMaxResistance = 0.020000 }

ContactCode "TopVia1EWNS" { contactCodeNumber = 17 cutLayer = "TopVia1" lowerLayer = "Metal5" upperLayer = "TopMetal1" isDefaultContact = 1 cutWidth = 0.4200 cutHeight = 0.4200 lowerLayerEncWidth = 0.1000 lowerLayerEncHeight = 0.1000 upperLayerEncWidth = 0.6100 upperLayerEncHeight = 0.6100 minCutSpacing = 0.4200 unitMinResistance = 0.004000 unitNomResistance = 0.004000 unitMaxResistance = 0.004000 }
ContactCode "TopVia2EWNS" { contactCodeNumber = 18 cutLayer = "TopVia2" lowerLayer = "TopMetal1" upperLayer = "TopMetal2" isDefaultContact = 1 cutWidth = 0.9000 cutHeight = 0.9000 lowerLayerEncWidth = 0.5000 lowerLayerEncHeight = 0.5000 upperLayerEncWidth = 0.5500 upperLayerEncHeight = 0.5500 minCutSpacing = 1.0600 unitMinResistance = 0.002200 unitNomResistance = 0.002200 unitMaxResistance = 0.002200 }
