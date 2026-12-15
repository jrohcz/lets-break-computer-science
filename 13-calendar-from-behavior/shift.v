module top(input clk, input edit, input [2:0] slot, output busy);
reg [7:0] q = 0;
assign busy=q[0];
always @(posedge clk) q <= edit ? q ^ (8'b1 << slot) : {q[0], q[7:1]};
endmodule
