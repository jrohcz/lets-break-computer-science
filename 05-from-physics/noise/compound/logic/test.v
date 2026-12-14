module test;
  reg clk;
  reg [20:0] sense;
  reg [7:0] request;
  wire [7:0] decoded;
  wire [17:0] targets;
  reg [54:0] stimulus [0:4095];
  integer i;
  codec dut(.clk(clk), .sense(sense), .request(request), .decoded(decoded), .targets(targets));
  initial begin
    clk=0;
    $readmemh("stimulus.hex",stimulus);
    for(i=0;i<4097;i=i+1) begin
      if(i<4096) {sense,request}=stimulus[i][54:26];
      #5 clk=1;
      #2;
      if(i>0 && {decoded,targets} !== stimulus[i-1][25:0])
        $fatal(1,"edge=%d expected=%h got=%h",i,stimulus[i-1][25:0],{decoded,targets});
      #3 clk=0;
    end
    $display("PASS 4096 back-to-back responses");
    $finish;
  end
endmodule
