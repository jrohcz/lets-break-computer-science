// Fixed 32768-person observer. Set PORT_LOG2 to 1, 2, 3 or 4.
// Three words of W bits hold W consecutive triples, without slack.
// Every word has its own access enables and forwarding path.
module population #(
    parameter PORT_LOG2 = 4
) (
    input wire clk, input wire reset,
    input wire valid, input wire [14:0] person,
    input wire [2:0] mask, input wire value,
    output reg ready, output reg result_valid, output reg [15:0] count
);
    localparam LG = PORT_LOG2;
    localparam W = 1 << LG;
    localparam AW = 15-LG;
    localparam D = AW-3;
    localparam BITS = 3*W;
    reg [AW-1:0] clear_addr, previous;
    reg [LG-1:0] lane;
    reg [2:0] select_bits;
    reg pending, set_bit;
    wire [AW-1:0] incoming = person[14:LG];
    wire [LG-1:0] slot = person[LG-1:0];
    wire fetch = !reset && ready && valid && (|mask);
    wire commit = !reset && ready && pending && (|select_bits);
    wire clearing = !reset && !ready;
    wire [AW-1:0] dst = clearing ? clear_addr : previous;

    wire [BITS-1:0] old_row;
    wire [LG+1:0] shift = lane * 3;
    wire [2:0] old_cell = old_row[shift+:3];
    wire [2:0] new_cell = set_bit ? old_cell | select_bits : old_cell & ~select_bits;
    wire [BITS-1:0] changes = {{(BITS-3){1'b0}},old_cell ^ new_cell} << shift;
    wire [BITS-1:0] new_row = changes ^ old_row;
    wire [BITS-1:0] data = clearing ? {BITS{1'b0}} : new_row;
    wire was_ok = &old_cell;
    wire now_ok = &new_cell;
    wire [2:0] need_read, write_word, conflict;
    reg [2:0] bypass;
    reg [BITS-1:0] forwarded;

    genvar i, b;
    generate for (i=0; i<3; i=i+1) begin: part
        localparam FIRST = (i*W)/3;
        localparam LAST = ((i+1)*W-1)/3;
        assign need_read[i] = fetch && slot>=FIRST && slot<=LAST;
        assign write_word[i] = commit && (|changes[i*W+:W]);
        assign conflict[i] = need_read[i] && write_word[i] && (previous==incoming);
        wire [W-1:0] heads [0:7];
        for (b=0; b<8; b=b+1) begin: bank
            reg [W-1:0] mem [0:(1<<D)-1];
            reg [W-1:0] out;
            always @(posedge clk) begin
                if (need_read[i] && !conflict[i] && incoming[AW-1:D]==b)
                    out <= mem[incoming[D-1:0]];
                if ((clearing || write_word[i]) && dst[AW-1:D]==b)
                    mem[dst[D-1:0]] <= data[i*W+:W];
            end
            assign heads[b] = out;
        end
        always @(posedge clk) begin
            if (reset) bypass[i] <= 0;
            else begin
                bypass[i] <= conflict[i];
                if (conflict[i]) forwarded[i*W+:W] <= new_row[i*W+:W];
            end
        end
        assign old_row[i*W+:W] = bypass[i] ? forwarded[i*W+:W] : heads[previous[AW-1:D]];
    end endgenerate

    always @(posedge clk) begin
        if (reset) begin
            ready <= 0;
            clear_addr <= 0;
            pending <= 0;
            count <= 0;
            result_valid <= 0;
        end else if (!ready) begin
            ready <= &clear_addr;
            clear_addr <= clear_addr + 1'b1;
        end else begin
            pending <= valid;
            result_valid <= pending;
            if (valid) begin
                select_bits <= mask;
                previous <= incoming;
                lane <= slot;
                set_bit <= value;
            end
            if (commit && (now_ok != was_ok))
                count <= count + {{15{was_ok}},1'b1};
        end
    end
endmodule
