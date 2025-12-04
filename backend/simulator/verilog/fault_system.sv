module fault_system (
    input  wire        clk,
    input  wire        rst_n,
    input  wire [31:0] axi_command,
    output reg  [31:0] axi_status,
    output reg  [7:0]  rep0_out,
    output reg  [7:0]  rep1_out,
    output reg  [7:0]  rep2_out,
    output wire        fault_detected
);
assign fault_detected = (rep0_out != rep1_out) || (rep0_out != rep2_out);
always @(posedge clk) begin
    if (!rst_n) begin
        rep0_out <= 8'hAA;
        rep1_out <= 8'hAA;
        rep2_out <= 8'hAA;
    end else begin
        rep0_out <= rep0_out + 1;
        rep2_out <= rep0_out;          // copy → always correct
        // rep1 is overwritten externally by test-bench (ICAP)
    end
end
endmodule