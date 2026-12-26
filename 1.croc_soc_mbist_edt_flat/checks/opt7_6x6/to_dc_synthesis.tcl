set_svf croc_chip.svf
define_design_lib work -path work

set tessent_hierarchy_separator /
set preserve_type icl_extract
set PDK_ROOT ../../tech
set design_name croc_chip
set design_id rtl2

source ../2.insert_occ_edt/for_dc_synthesis_edt_occ.tcl
source ../tsdb_outdir/dft_inserted_designs/${design_name}_${design_id}.dft_inserted_design/${design_name}.sdc
tessent_set_default_variables
elaborate ${design_name}
link
check_design
current_design ${design_name}

set sram_cells [get_cells -quiet -hier -filter "ref_name == RM_IHPSG13_1P_256x64_c2_bm_bist"]
puts "LINKED_SRAM_INSTANCES=[sizeof_collection $sram_cells]"
if {[sizeof_collection $sram_cells] > 0} {
    set_dont_touch $sram_cells true
}

set preserve_instances [tessent_get_preserve_instances ${preserve_type}]
set_boundary_optimization $preserve_instances false
set_ungroup $preserve_instances false
set compile_seqmap_propagate_high_effort false
set compile_seqmap_enable_output_inversion true
set compile_delete_unloaded_sequential_cells false

set optimize_instances [tessent_get_optimize_instances]
set_boundary_optimization $optimize_instances true
set size_only_instances [tessent_get_size_only_instances]
set_size_only -all_instances $size_only_instances

tessent_create_functional_clocks
source ../checks/timing/croc_test_clocks.tcl
tessent_constrain_${design_name}_non_modal

set_wire_load_mode enclosed

# Stage 1: Preserve Tessent DFT subdesigns via standard compile (prevents compile_ultra polarity inversion / T3-1..4)
set dft_subdesigns [list]
foreach_in_collection inst $preserve_instances {
    if {[get_attribute $inst is_hierarchical] == "true"} {
        set ref [get_attribute $inst ref_name]
        if {$ref ne "RM_IHPSG13_1P_256x64_c2_bm_bist" && [lsearch -exact $dft_subdesigns $ref] < 0} {
            lappend dft_subdesigns $ref
        }
    }
}
foreach d $dft_subdesigns {
    current_design $d
    set_wire_load_mode enclosed
    compile
}
current_design ${design_name}
set_dont_touch $preserve_instances true

# Stage 2: High-effort DC Ultra on functional SoC with REAL SRAM timing arcs
set_wire_load_mode enclosed
compile_ultra -no_autoungroup -no_boundary_optimization
set_dont_touch $preserve_instances false
set sram_cells_post [get_cells -quiet -hier -filter "ref_name == RM_IHPSG13_1P_256x64_c2_bm_bist"]
if {[sizeof_collection $sram_cells_post] > 0} {
    set_dont_touch $sram_cells_post false
}
set_svf -off

report_area > mbist_edt_area.rpt
report_power > mbist_edt_power.rpt
report_qor > mbist_edt_qor.rpt
report_timing -group clk_i -max_paths 5 -significant_digits 4 > mbist_edt_timing.rpt

# Export leaf cells on critical clk_i paths (slack < 1.0 ns) for Timing-Aware TPI protection in Step 4
set fp [open "critical_cells_for_notpi.list" "w"]
set seen [dict create]
set cpaths [get_timing_paths -group clk_i -max_paths 250 -slack_lesser_than 1.0 -nworst 1]
foreach_in_collection p $cpaths {
    foreach_in_collection pt [get_attribute $p points] {
        set obj [get_attribute $pt object]
        if {[get_attribute -quiet $obj object_class] eq "pin"} {
            set cell [get_cells -quiet -of_objects $obj]
            if {[sizeof_collection $cell] == 1} {
                set cname [get_object_name $cell]
                if {![dict exists $seen $cname]} {
                    dict set seen $cname 1
                    puts $fp $cname
                }
            }
        }
    }
}
close $fp
puts "CRITICAL_NOTPI_CELLS=[dict size $seen]"

write -f verilog -hierarchy -output croc_chip_synthesized.vg
exit
