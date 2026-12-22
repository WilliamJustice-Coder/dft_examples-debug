# ==============================================================================
# Croc SoC Example 1 (IHP SG13G2 130nm) — Parametric External Board I/O Budget Template
# Generated from PrimeTime post-layout RC-annotated characterization (S7 signoff)
#
# IMPORTANT HONESTY NOTICE:
#   - This file is a PARAMETRIC CHIP-SIDE ENVELOPE TEMPLATE, NOT a measured PCB
#     or Advantest V93000 load-board specification.
#   - Replace BOARD_* variables below with measured PCB trace, package, receiver,
#     or 93K DIB/channel skew numbers before hardware signoff.
#   - Baseline reference: S7 v5 routed.clean.vg + routed.spef (0 PARA-006, typ 1.20V 25C).
#   - See companion io_budget_table.csv for exact per-port PrimeTime numbers.
# ==============================================================================

# ------------------------------------------------------------------------------
# 1. Measured Chip-Side Timing Facts (PrimeTime propagated clocks, typ 1.20V 25C)
# ------------------------------------------------------------------------------
# (A) JTAG Debug Port (jtag_tck_i = 10 MHz / 100.0 ns period):
#     - Inputs  (jtag_tdi_i, jtag_tms_i, jtag_trst_ni):
#         Available setup budget at 0 ns input delay : 50.36 ns .. 100.04 ns
#         Minimum required external hold after edge  : 1.58 ns (worst: jtag_trst_ni)
#     - Output  (jtag_tdo_o, negedge launch @ 50 ns):
#         Chip T_co window relative to jtag_tck_i    : 65.00 ns .. 65.92 ns
#         Available board + receiver setup budget    : 34.08 ns
#
# (B) SoC Slow / Asynchronous Peripheral Ports (clk_i = 100 MHz / 10.0 ns period):
#     - CRITICAL PHYSICAL FACT: croc_chip has NO on-chip PLL/DLL zero-delay deskew.
#       The propagated clock insertion delay of clk_i (pad_clk_i -> OCC -> H-tree CTS)
#       is ~9.2..13.5 ns. Therefore:
#       * Inputs (fetch_en_i, rst_ni, ref_clk_i, uart_rx_i, gpio0..31_io):
#         All enter through 2-FF synchronizers / reset syncs. If constrained as
#         synchronous to clk_i, they have >10.69 ns setup headroom but require
#         2.04..6.08 ns external hold due to internal clock insertion latency.
#       * Outputs (uart_tx_o, status_o, unused0..3_o, gpio0..31_io):
#         Real chip T_co relative to external clk_i pin is 12.02..19.36 ns
#         (spanning >1 cycle of 10 ns clk_i). Do NOT constrain as single-cycle
#         10 ns synchronous outputs; model as 2-cycle (20 ns) or asynchronous
#         peripheral interfaces, and strobe on 93K using measured T_co windows.
#     - unused7_o is structurally constant/unclocked in func view (no clock path).
# ------------------------------------------------------------------------------

# ------------------------------------------------------------------------------
# 2. User-Configurable External Board / Load-Board Parameters (ns)
#    (Placeholder engineering defaults inside safe envelope — replace with real PCB specs!)
# ------------------------------------------------------------------------------
set BOARD_JTAG_IN_MAX_NS     20.0   ;# Must be <= 49.8 ns (with 0.5 ns guardband)
set BOARD_JTAG_IN_MIN_NS      2.5   ;# Must be >= 1.58 ns + guardband
set BOARD_JTAG_OUT_MAX_NS    20.0   ;# Must be <= 33.5 ns (with 0.5 ns guardband)
set BOARD_JTAG_OUT_MIN_NS     0.0   ;# Chip min T_co is 65.00 ns

# SoC peripheral ports modeled as 2-cycle (20 ns) boundary budget vs clk_i
# (Alternatively, keep as asynchronous interfaces per system specification.)
set BOARD_SOC_IN_MAX_NS       3.0   ;# Safe envelope <= 10.1 ns
set BOARD_SOC_IN_MIN_NS       6.5   ;# Must exceed internal clk_i latency (6.08 ns worst) if synchronous
set BOARD_SOC_OUT_MAX_NS      0.2   ;# With 2-cycle (20 ns) MCP: 20.0 - 19.36 = 0.64 ns max headroom
set BOARD_SOC_OUT_MIN_NS      0.0   ;# Chip min T_co is 12.02 ns (gpio14_io)

# ------------------------------------------------------------------------------
# 3. Apply Parametric Constraints to Previously Unconstrained Boundary Ports
#    (Leaves already-constrained TAP tck_p/tms_p/tdi_p/trst_p/tdo_p and
#     EDT unused0..5_i / unused4..6_o untouched!)
# ------------------------------------------------------------------------------
set jtag_in_ports  [get_ports {jtag_tdi_i jtag_tms_i jtag_trst_ni}]
set jtag_out_ports [get_ports {jtag_tdo_o}]

set_input_delay  -max $BOARD_JTAG_IN_MAX_NS  -clock jtag_tck_i $jtag_in_ports
set_input_delay  -min $BOARD_JTAG_IN_MIN_NS  -clock jtag_tck_i $jtag_in_ports
set_output_delay -max $BOARD_JTAG_OUT_MAX_NS -clock jtag_tck_i $jtag_out_ports
set_output_delay -min $BOARD_JTAG_OUT_MIN_NS -clock jtag_tck_i $jtag_out_ports

set soc_in_ports [get_ports {fetch_en_i ref_clk_i rst_ni uart_rx_i gpio*_io}]
set soc_out_ports [get_ports {status_o uart_tx_o unused0_o unused1_o unused2_o unused3_o unused7_o gpio*_io}]

set_input_delay  -max $BOARD_SOC_IN_MAX_NS  -clock clk_i $soc_in_ports
set_input_delay  -min $BOARD_SOC_IN_MIN_NS  -clock clk_i $soc_in_ports
set_output_delay -max $BOARD_SOC_OUT_MAX_NS -clock clk_i $soc_out_ports
set_output_delay -min $BOARD_SOC_OUT_MIN_NS -clock clk_i $soc_out_ports

# 2-cycle output boundary alignment reflecting ~11-14 ns non-PLL clk_i insertion delay
set_multicycle_path -setup 2 -to $soc_out_ports
set_multicycle_path -hold  1 -to $soc_out_ports
