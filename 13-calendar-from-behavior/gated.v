module top(input clk, input edit, input [2:0] slot, output busy);
  reg [7:0] q = 0;
  reg [2:0] p = 0;
  wire [2:0] pos = {p[2], ^p[2:1], ^p};
  wire [2:0] inc = pos + 3'd1;
  wire [2:0] dest = pos + slot;
  assign busy = q[pos];
  always @(posedge clk)
    if (edit) q <= q ^ (8'b1 << dest);
    else if ((|q) && !(&q)) p <= inc ^ (inc >> 1);
endmodule
