// Fixed-function observer. No firmware, instruction memory or soft CPU.
// Each input lane changes one of the three conditions. A zero mask is a
// read-only query and a multi-hot mask sets the selected conditions together.
// All interface signals are synchronous. Apply reset before using the device.
module population #(
    parameter ID_BITS = 15
) (
    input wire clk, input wire reset,
    input wire valid, input wire [ID_BITS-1:0] person,
    input wire [2:0] mask, input wire value,
    output reg ready, output reg result_valid, output reg [ID_BITS:0] count
);
    localparam AW = ID_BITS - 1;
    localparam DEPTH = 1 << AW;
    // Two 3-bit people share a 6-bit word. iCE40 2048x2 banks pack these
    // bits without the unused fourth bit of a naive 3-bit-wide bank.
`ifndef LOCAL_READS
    reg [5:0] store [0:DEPTH-1];
    reg [5:0] from_ram;
`else
    wire [5:0] from_ram;
`endif
    reg [AW-1:0] clear_addr;
    reg [5:0] forwarded;
    reg pending, bypass, lane, set_bit;
    reg [2:0] select_bits;
    reg [AW-1:0] previous;

    wire [5:0] old_pair = bypass ? forwarded : from_ram;
    wire [2:0] old_cell = lane ? old_pair[5:3] : old_pair[2:0];
    wire [2:0] new_cell = (old_cell & ~select_bits) | ({3{set_bit}} & select_bits);
    wire [5:0] new_pair = lane ? {new_cell,old_pair[2:0]} : {old_pair[5:3],new_cell};
    wire was_ok = &old_cell;
    wire now_ok = &new_cell;
    wire accept = ready && valid && !reset;
    wire fetch = accept && (|mask);
    wire commit = ready && pending && (|select_bits) && !reset;
    wire write_cell = commit && (old_cell != new_cell);
    wire [AW-1:0] incoming = person[ID_BITS-1:1];
    // Match the word, not just the person. A write to the other half of the
    // word on the next cycle must also see the newly committed full pair.
    wire conflict = write_cell && fetch && (previous == incoming);
    wire clearing = !reset && !ready;
    wire [AW-1:0] dst = clearing ? clear_addr : previous;
    wire [5:0] data = clearing ? 6'd0 : new_pair;

`ifdef LOCAL_READS
    // Select before reading. Each bank returns a pair of people.
    wire [5:0] heads [0:7];
    genvar b;
    generate for (b=0; b<8; b=b+1) begin: bank
        reg [5:0] store [0:DEPTH/8-1];
        reg [5:0] out;
        always @(posedge clk) begin
            if (fetch && !conflict && incoming[AW-1:AW-3]==b)
                out <= store[incoming[AW-4:0]];
            if ((clearing || write_cell) && dst[AW-1:AW-3]==b)
                store[dst[AW-4:0]] <= data;
        end
        assign heads[b] = out;
    end endgenerate
    assign from_ram = heads[previous[AW-1:AW-3]];
`else
    always @(posedge clk) begin
        if (fetch && !conflict) from_ram <= store[incoming];
        if (clearing || write_cell) store[dst] <= data;
    end
`endif

    always @(posedge clk) begin
        if (reset) begin
            ready <= 0;
            clear_addr <= 0;
            pending <= 0;
            bypass <= 0;
            count <= 0;
            result_valid <= 0;
        end else if (!ready) begin
            // All prior state is explicitly discarded after reset.
            ready <= &clear_addr;
            clear_addr <= clear_addr + 1'b1;
        end else begin
            pending <= valid;
            result_valid <= pending;
            bypass <= conflict;
            if (conflict) forwarded <= new_pair;
            if (valid) begin
                select_bits <= mask;
                previous <= incoming;
                lane <= person[0];
                set_bit <= value;
            end
            if (commit && (now_ok != was_ok))
                count <= count + {{ID_BITS{was_ok}},1'b1};
        end
    end
endmodule
