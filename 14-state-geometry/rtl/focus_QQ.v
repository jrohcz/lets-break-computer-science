// bits 10:8 are captured BEFORE motion, valid through this command
// sense[11] selects the post-motion query. All data marks are fresh.
module top(input [11:0] sense, input edit, input [2:0] slot,
    output [7:0] chosen, output busy,
    output [5:0] plus,minus);
wire post = sense[11];
wire [2:0] z = sense[10:8];
wire [2:0] now = z ^ (z>>1) ^ (z>>2);
wire [2:0] target = now + (post ? {2'b00,!edit} : slot);
wire [7:0] loc = (8'b1<<target);
wire [7:0] data = sense[7:0];
wire act = !post & edit;
wire tick = !post & !edit;
assign busy = post & (|(data & loc));
wire h0 = (|loc[1:0]);
wire u0 = ((^data[1:0])==target[0]);
assign chosen[1:0] = post ? loc[1:0] : {2{edit & h0}};
assign plus[0] = act & h0 & u0;
assign minus[0] = act & h0 & !u0;
wire h1 = (|loc[3:2]);
wire u1 = ((^data[3:2])==target[0]);
assign chosen[3:2] = post ? loc[3:2] : {2{edit & h1}};
assign plus[1] = act & h1 & u1;
assign minus[1] = act & h1 & !u1;
wire h2 = (|loc[5:4]);
wire u2 = ((^data[5:4])==target[0]);
assign chosen[5:4] = post ? loc[5:4] : {2{edit & h2}};
assign plus[2] = act & h2 & u2;
assign minus[2] = act & h2 & !u2;
wire h3 = (|loc[7:6]);
wire u3 = ((^data[7:6])==target[0]);
assign chosen[7:6] = post ? loc[7:6] : {2{edit & h3}};
assign plus[3] = act & h3 & u3;
assign minus[3] = act & h3 & !u3;
assign plus[4] = tick & !z[2] & (now!=3);
assign minus[4] = tick & z[2] & (now!=7);
assign plus[5] = tick & (now==3);
assign minus[5] = tick & (now==7);
endmodule
