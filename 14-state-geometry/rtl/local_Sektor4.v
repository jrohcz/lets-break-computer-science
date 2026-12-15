// Physical progress through each command is externally strobed.
// sense[MSB] is 0 for actuation and 1 for the final occupancy query.
module top(input [16:0] sense, input edit, input [2:0] slot,
    output busy,fault, output [4:0] plus,minus,
    output [3:0] chosen, output [7:0] guide, output orient);
wire post=sense[16];
wire ask=post | edit;
wire [2:0] offset=post ? 0 : slot;
assign orient=ask;
assign guide = ask ? (8'd1 << offset) : 0;
wire [7:0] pad=sense[15:8];
wire ok=(|pad) & ((pad & (pad-8'd1))==0);
wire [7:0] hits = (ask & ok) ? pad : 0;
wire [3:0] reject, status, up;
wire [1:0] m0=sense[1:0];
assign chosen[0]=hits[0] | hits[1];
assign reject[0]=chosen[0] & !((m0==2'd0) | (m0==2'd1) | (m0==2'd3) | (m0==2'd2));
assign status[0]=(hits[0] & ((m0==2'd1) | (m0==2'd3))) | (hits[1] & ((m0==2'd3) | (m0==2'd2)));
assign up[0]=(hits[1]==((m0==2'd1) | (m0==2'd2)));
wire [1:0] m1=sense[3:2];
assign chosen[1]=hits[2] | hits[3];
assign reject[1]=chosen[1] & !((m1==2'd0) | (m1==2'd1) | (m1==2'd3) | (m1==2'd2));
assign status[1]=(hits[2] & ((m1==2'd1) | (m1==2'd3))) | (hits[3] & ((m1==2'd3) | (m1==2'd2)));
assign up[1]=(hits[3]==((m1==2'd1) | (m1==2'd2)));
wire [1:0] m2=sense[5:4];
assign chosen[2]=hits[4] | hits[5];
assign reject[2]=chosen[2] & !((m2==2'd0) | (m2==2'd1) | (m2==2'd3) | (m2==2'd2));
assign status[2]=(hits[4] & ((m2==2'd1) | (m2==2'd3))) | (hits[5] & ((m2==2'd3) | (m2==2'd2)));
assign up[2]=(hits[5]==((m2==2'd1) | (m2==2'd2)));
wire [1:0] m3=sense[7:6];
assign chosen[3]=hits[6] | hits[7];
assign reject[3]=chosen[3] & !((m3==2'd0) | (m3==2'd1) | (m3==2'd3) | (m3==2'd2));
assign status[3]=(hits[6] & ((m3==2'd1) | (m3==2'd3))) | (hits[7] & ((m3==2'd3) | (m3==2'd2)));
assign up[3]=(hits[7]==((m3==2'd1) | (m3==2'd2)));
assign fault=(orient & !ok) | (|reject);
assign busy=post & !fault & (|status);
wire writing=!post & !fault;
assign plus[0]=writing & chosen[0] & up[0];
assign minus[0]=writing & chosen[0] & !up[0];
assign plus[1]=writing & chosen[1] & up[1];
assign minus[1]=writing & chosen[1] & !up[1];
assign plus[2]=writing & chosen[2] & up[2];
assign minus[2]=writing & chosen[2] & !up[2];
assign plus[3]=writing & chosen[3] & up[3];
assign minus[3]=writing & chosen[3] & !up[3];
assign plus[4]=writing & !edit & (1'b1);
assign minus[4]=writing & !edit & (1'b0);
endmodule
