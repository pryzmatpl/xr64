set pdk /pdk/ihp-sg13g2
if {[file exists /work/harden/placement-overrides.tcl]} { source /work/harden/placement-overrides.tcl }
if {![info exists PLACEMENT_DENSITY]} { set PLACEMENT_DENSITY 0.40 }
read_lef $pdk/libs.ref/sg13g2_stdcell/lef/sg13g2_tech.lef
read_lef $pdk/libs.ref/sg13g2_stdcell/lef/sg13g2_stdcell.lef
read_lef $pdk/libs.ref/sg13g2_sram/lef/RM_IHPSG13_1P_8192x32_c4.lef
# The I/O cells live in their own LEF: the pad ring cannot be built without
# it.
read_lef $pdk/libs.ref/sg13g2_io/lef/sg13g2_io.lef
read_liberty $pdk/libs.ref/sg13g2_stdcell/lib/sg13g2_stdcell_typ_1p20V_25C.lib
read_liberty $pdk/libs.ref/sg13g2_sram/lib/RM_IHPSG13_1P_8192x32_c4_typ_1p20V_25C.lib
read_verilog /work/harden/netlist/top_netlist.v
link_design photonip_xr64_lp_flat
# The die is sized by the design that was synthesised, not by an estimate of
# it: the plan's die is the floor, and the measurement says how much room the
# cells need. The measurement is written by harden/measure_area.py after the
# synthesis; without it the plan's floor is used.
set die_w 4010
set die_h 7050
set core_x 260
set core_y 260
set core_w [expr {$die_w - 2 * $core_x}]
set core_h [expr {$die_h - 2 * $core_y}]
if {[file exists /work/harden/physical-die.tcl]} { source /work/harden/physical-die.tcl }
initialize_floorplan -die_area [list 0 0 $die_w $die_h] -core_area [list $core_x $core_y [expr {$core_x + $core_w}] [expr {$core_y + $core_h}]] -site CoreSite
read_sdc /work/harden/constraints/top.sdc
make_tracks Metal1 -x_pitch 0.48 -y_pitch 0.42
make_tracks Metal2 -x_pitch 0.48 -y_pitch 0.42
make_tracks Metal3 -x_pitch 0.48 -y_pitch 0.42
make_tracks Metal4 -x_pitch 0.48 -y_pitch 0.42
make_tracks Metal5 -x_pitch 0.48 -y_pitch 0.42
make_tracks TopMetal1 -x_pitch 3.28 -y_pitch 3.28 -x_offset 1.64 -y_offset 1.64
make_tracks TopMetal2 -x_pitch 4 -y_pitch 4 -x_offset 2 -y_offset 2
if {[file exists /work/harden/macro-overrides.tcl]} {
  source /work/harden/macro-overrides.tcl
} else {
place_inst -name u_sram.u_bank0 -location {180 180.18} -orientation R90 -status FIRM
place_inst -name u_sram.u_bank1 -location {868.32 180.18} -orientation R90 -status FIRM
place_inst -name u_sram.u_bank2 -location {1556.64 180.18} -orientation R90 -status FIRM
place_inst -name u_sram.u_bank3 -location {2244.96 180.18} -orientation R90 -status FIRM
place_inst -name u_sram.u_bank4 -location {180 1820.28} -orientation R90 -status FIRM
place_inst -name u_sram.u_bank5 -location {868.32 1820.28} -orientation R90 -status FIRM
place_inst -name u_sram.u_bank6 -location {1556.64 1820.28} -orientation R90 -status FIRM
place_inst -name u_sram.u_bank7 -location {2244.96 1820.28} -orientation R90 -status FIRM
place_inst -name u_npu_tile_sram.u_sram -location {3083.52 180.18} -orientation R90 -status FIRM
place_inst -name u_npu_tile_sram.u_sram1 -location {3083.52 1820.28} -orientation R90 -status FIRM
place_inst -name u_npu_tile_sram.u_sram2 -location {3083.52 3460.38} -orientation R90 -status FIRM
place_inst -name u_npu_tile_sram.u_sram3 -location {3083.52 5100.48} -orientation R90 -status FIRM
}
# Keep standard cells clear of the hard-macro boundaries: the placer does not
# enforce macro pin/obstruction spacing in global placement, and a 0.1 µm
# stdcell-to-macro gap is a real M1 spacing violation.
cut_rows -halo_width_x 2 -halo_width_y 2
place_pin -pin_name "clk" -layer Metal3 -location [list [expr {"left" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 99.96}]] -pin_size {720 200} -placed_status
place_pin -pin_name "rst_n" -layer Metal3 -location [list [expr {"left" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 713.16}]] -pin_size {720 200} -placed_status
place_pin -pin_name "rtc_clk" -layer Metal3 -location [list [expr {"left" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 1325.94}]] -pin_size {720 200} -placed_status
place_pin -pin_name "uart_rx" -layer Metal3 -location [list [expr {"left" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 1939.14}]] -pin_size {720 200} -placed_status
place_pin -pin_name "spi_miso" -layer Metal3 -location [list [expr {"left" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 2551.92}]] -pin_size {720 200} -placed_status
place_pin -pin_name "jtag_tck" -layer Metal3 -location [list [expr {"left" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 3165.12}]] -pin_size {720 200} -placed_status
place_pin -pin_name "jtag_tms" -layer Metal3 -location [list [expr {"left" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 3777.9}]] -pin_size {720 200} -placed_status
place_pin -pin_name "jtag_tdi" -layer Metal3 -location [list [expr {"left" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 4391.1}]] -pin_size {720 200} -placed_status
place_pin -pin_name "jtag_trst_n" -layer Metal3 -location [list [expr {"left" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 5003.88}]] -pin_size {720 200} -placed_status
place_pin -pin_name "link_rx_p" -layer Metal3 -location [list [expr {"left" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 5617.08}]] -pin_size {720 200} -placed_status
place_pin -pin_name "link_rx_n" -layer Metal3 -location [list [expr {"left" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 6229.86}]] -pin_size {720 200} -placed_status
place_pin -pin_name "uart_tx" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 359.94}]] -pin_size {720 200} -placed_status
place_pin -pin_name "spi_sck" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 619.08}]] -pin_size {720 200} -placed_status
place_pin -pin_name "spi_mosi" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 879.06}]] -pin_size {720 200} -placed_status
place_pin -pin_name "spi_cs_n" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 1138.2}]] -pin_size {720 200} -placed_status
place_pin -pin_name "i2c_scl" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 1398.18}]] -pin_size {720 200} -placed_status
place_pin -pin_name "jtag_tdo" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 1656.9}]] -pin_size {720 200} -placed_status
place_pin -pin_name "link_tx_p" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 1916.88}]] -pin_size {720 200} -placed_status
place_pin -pin_name "link_tx_n" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 2176.86}]] -pin_size {720 200} -placed_status
place_pin -pin_name "status[0]" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 2436}]] -pin_size {720 200} -placed_status
place_pin -pin_name "status[1]" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 2695.98}]] -pin_size {720 200} -placed_status
place_pin -pin_name "status[2]" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 2955.12}]] -pin_size {720 200} -placed_status
place_pin -pin_name "status[3]" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 3215.1}]] -pin_size {720 200} -placed_status
place_pin -pin_name "status[4]" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 3475.08}]] -pin_size {720 200} -placed_status
place_pin -pin_name "status[5]" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 3733.8}]] -pin_size {720 200} -placed_status
place_pin -pin_name "status[6]" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 3994.2}]] -pin_size {720 200} -placed_status
place_pin -pin_name "status[7]" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 4252.92}]] -pin_size {720 200} -placed_status
place_pin -pin_name "i2c_sda" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 4512.9}]] -pin_size {720 200} -placed_status
place_pin -pin_name "gpio[0]" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 4772.04}]] -pin_size {720 200} -placed_status
place_pin -pin_name "gpio[1]" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 5032.02}]] -pin_size {720 200} -placed_status
place_pin -pin_name "gpio[2]" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 5292}]] -pin_size {720 200} -placed_status
place_pin -pin_name "gpio[3]" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 5551.14}]] -pin_size {720 200} -placed_status
place_pin -pin_name "gpio[4]" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 5811.12}]] -pin_size {720 200} -placed_status
place_pin -pin_name "gpio[5]" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 6069.84}]] -pin_size {720 200} -placed_status
place_pin -pin_name "gpio[6]" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 6329.82}]] -pin_size {720 200} -placed_status
place_pin -pin_name "gpio[7]" -layer Metal3 -location [list [expr {"right" eq "left" ? $core_x : $core_x + $core_w}] [expr {$core_y + 6589.8}]] -pin_size {720 200} -placed_status
# The I/O pad ring: its cells, signal stubs and package-facing landings.
# It is sourced after the core placement and before the fillers/PDN, so the
# router sees the pads and can reach the landings.  padframe.py is a separate
# stage; a missing ring is reported, never silently skipped.
if {[file exists /work/harden/pnr/padframe_ring.tcl]} {
  source /work/harden/pnr/padframe_ring.tcl
} else {
  puts "PADFRAME_WARN: no padframe_ring.tcl; the die has no I/O pads"
}

global_placement -density $PLACEMENT_DENSITY -routability_driven
detailed_placement
set_wire_rc -signal -layer Metal3
set_wire_rc -clock -layer Metal3
# Buffer high-fanout control nets before CTS. The synthesized netlist is
# area-mapped, not fanout-mapped; without this a reset/enable net can fan out
# to hundreds of flops and dominate the critical path.
set_max_fanout 12 [current_design]
set_max_transition 0.8 [current_design]
repair_design
detailed_placement
clock_tree_synthesis -buf_list {sg13g2_buf_1 sg13g2_buf_2 sg13g2_buf_4 sg13g2_buf_8} -root_buf sg13g2_buf_16 -clk_nets {clk rst_n} -sink_clustering_enable
repair_clock_nets
detailed_placement
# Fill empty sites before routing so TritonRoute sees the filler rails as
# obstructions. Placing fillers after routing causes Metal1 spacing violations
# between the filler VDD/VSS rails and signal wires.
filler_placement {sg13g2_fill_1 sg13g2_fill_2 sg13g2_fill_4 sg13g2_fill_8}
# The power grid, before the routing: the router keeps away from the rails,
# and the IR solve is a question about the grid.
source /work/harden/pdn.tcl
write_db /work/harden/pnr/top_placed.odb
write_def /work/harden/pnr/top_placed.def
write_verilog /work/harden/netlist/top_cts_netlist.v
puts "TOP_PLACED_DONE"
exit
