# XR64 power-grid ARM X — the band straps, with the refusals caught (measured on the place stage, 20261221T125801Z)

Change, TWO parts:

1. THE DE-POISONING. The grid on disk sourced
   harden/pdn_armw_bandstraps.tcl, and that file raised an uncaught
   error:

       [ERROR PDN-0185] Insufficient width (4033.44 um) to add straps
       on layer Metal2 in grid "core_grid" with total strap width
       0.4 um and offset 4292.3 um.

   An error raised inside a sourced file stops the WHOLE place
   stage, so every place stage since 09:52Z measured NOTHING: the
   12:17Z run reported rc=1 and before == after, because it
   re-read the previous run's reports. The grid now sources
   harden/pdn_armx_bandstraps.tcl, whose every add_pdn_stripe is
   wrapped in `catch`: a refusal is RECORDED and the build
   CONTINUES.

2. THE BANDS. One strap per (pin, layer, axis, centre), measured
   from the pad pin's OWN geometry on that layer, with a SHORT
   GUARD: a strap whose extent overlaps the OPPOSITE net's own pin
   shape on that layer is skipped. The pads' VDD and VSS bands sit
   next to each other and SWAP between Metal3 and Metal4, so an
   unguarded strap on the wrong layer is a manufactured short.

The brief's `-net`/`-nets` lead is CLOSED and was NOT retried: the
grid on disk already carries `-nets {X}` on every live
add_pdn_stripe and `-net` on none.

| | before | after |
|---|---|---|
| pdn-vdd unconnected shapes | 777 | 370 |
| pdn-vss unconnected shapes | 644 | 304 |
| pdn-vdd+vss shorts | 11 | 11 |
| pdn-check ok | false | false |

place rc=0; PDN_OK=false; grid restored=no

The grid before this arm is at harden/pdn.tcl.bak-20261221T125801Z-armx-baseline.
