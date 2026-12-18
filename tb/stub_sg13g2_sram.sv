// A behavioural stand-in for the IHP SG13G2 SRAM macro.
//
// WHY THIS FILE EXISTS
//
// The flat top instantiates the vendor's SRAM macro directly:
//
//     (* keep *) RM_IHPSG13_1P_8192x32_c4 u_bank0 ( ... );
//
// The macro's model is a `.lib` file in the PDK, and the PDK is NOT
// redistributed in this repository — it is downloaded and indexed by
// commit. So a CI runner has no way to elaborate the top level: it has the
// RTL and no macro.
//
// That is not a hypothetical: the release shipped a top level that named
// four modules the tree did not carry, and the CI passed, because every
// gate read a JSON artefact produced somewhere else and none of them
// compiled the design. A gate that cannot compile the design cannot catch
// a design that does not compile.
//
// So the CI gate elaborates the top against THIS stub: the macro's
// PORT LIST is faithful — same names, same widths, same directions, same
// reset semantics as the PDK's model — and its BEHAVIOUR is a plain
// single-port memory.
//
// The port list is the part that matters for elaboration. If the RTL's
// instantiation and the macro's declaration ever drift apart — a renamed
// port, a changed width, a new port — the elaboration FAILS, which is
// exactly the signal the gate exists to give. The behaviour is irrelevant
// to that check: the gate elaborates, it does not simulate.
//
// THIS FILE IS NOT PART OF THE DESIGN.
//
// It is a test fixture. It is compiled by the CI elaboration gate and by
// nothing else. The synthesis flow reads `rtl/harden/` and never this
// directory, so the stub can never reach the silicon.
//
// The authority for the port list is the PDK's own model:
//   $PDK_ROOT/ihp-sg13g2/libs.ref/sg13g2_sram/lib/
//     RM_IHPSG13_1P_8192x32_c4_typ_1p20V_25C.lib
// If the PDK changes the macro, this file must change with it — and the
// elaboration gate is what will say so.

`timescale 1ns / 1ps

module RM_IHPSG13_1P_8192x32_c4 (
  input  logic        A_CLK,
  input  logic        A_MEN,
  input  logic        A_WEN,
  input  logic        A_REN,
  input  logic [12:0] A_ADDR,
  input  logic [31:0] A_DIN,
  input  logic        A_DLY,
  output logic [31:0] A_DOUT
);

  // 8192 words of 32 bits.
  logic [31:0] mem [0:8191];
  logic        dly_q;

  always_ff @(posedge A_CLK) begin
    if (A_MEN && A_WEN) begin
      mem[A_ADDR] <= A_DIN;
    end
    if (A_MEN && A_REN) begin
      // `A_DLY` is the macro's read latency select. The PDK's model ties
      // it high for the read-first-with-one-cycle-delay behaviour, and
      // the RTL drives it constant, so the stub honours it the same way.
      dly_q <= A_DLY;
    end
  end

  always_comb begin
    if (A_MEN && A_REN && dly_q) begin
      A_DOUT <= mem[A_ADDR];
    end else begin
      A_DOUT <= '0;
    end
  end

endmodule
