module tb;
    reg clk, reset, valid, value;
    reg [14:0] person;
    reg [2:0] mask;
    wire ready, result_valid;
    wire [15:0] count;
    population dut(clk,reset,valid,person,mask,value,ready,result_valid,count);

    integer file, n, code;
    reg [38:0] line;
    reg [17:0] expected;
`ifdef METER
    `include "meter.vh"
`endif
    initial begin
        file = $fopen("stimulus.hex", "r");
        if (!file) $fatal(1,"cannot read stimulus.hex");
        n = 0;
        clk = 0;
        while (!$feof(file)) begin
            code = $fscanf(file,"%h\n",line);
            if (code != 1) $fatal(1,"invalid vector");
            {reset,valid,person,mask,value,expected} = line;
            #5 clk=1;
            #1 n=n+1;
            if ({ready,result_valid,count} !== expected)
                $fatal(1,"cycle=%0d expected=%h got=%h",n,expected,{ready,result_valid,count});
            #4 clk=0;
        end
        if (!n) $fatal(1,"no stimulus");
        $display("PASS cycles=%0d",n);
        $fclose(file);
    end
endmodule
