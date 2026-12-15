// bits 10:8 are captured BEFORE motion, valid through this command
// sense[11] selects the post-motion query. All data marks are fresh.
module top(input [11:0] sense, input edit, input [2:0] slot,
    output [7:0] chosen, output busy,
    output [9:0] plus,minus);
wire post = sense[11];
wire [2:0] z = sense[10:8];
wire [2:0] now = z ^ (z>>1) ^ (z>>2);
wire [2:0] target = now + (post ? {2'b00,!edit} : slot);
wire [7:0] loc = (8'b1<<target);
wire [7:0] data = sense[7:0];
wire act = !post & edit;
wire tick = !post & !edit;
assign busy = post & (|(data & loc));
assign chosen = (post | edit) ? loc : 8'b0;
assign plus[7:0] = act ? (loc & ~data) : 8'b0;
assign minus[7:0] = act ? (loc & data) : 8'b0;
assign plus[8] = tick & !z[2] & (now!=3);
assign minus[8] = tick & z[2] & (now!=7);
assign plus[9] = tick & (now==3);
assign minus[9] = tick & (now==7);
endmodule
