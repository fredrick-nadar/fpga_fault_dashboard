`timescale 1ns/1ps
module tb;
reg clk=0, rst_n=0;
reg [31:0] axi_command=0;
wire [31:0] axi_status;
wire [7:0]  rep0_out, rep1_out, rep2_out;
wire        fault_detected;

fault_system uut (.*);

// ICAP command file reader
integer cmd;
initial begin
    cmd = $fopen("icap_cmd.txt","r");
    forever begin
        #10;
        if (cmd) begin
            int f; bit [31:0] d;
            if ($fscanf(cmd,"WRITE %d %x",f,d)==2) begin
                $display("ICAP frame=%d data=%x",f,d);
                if (f==123) uut.rep1_out <= uut.rep1_out ^ 8'hFF;
                $fclose(cmd);
                cmd = $fopen("icap_cmd.txt","r");
            end
        end
    end
end

always #5 clk = ~clk;
initial begin
    rst_n = 0; #100 rst_n = 1;
    $dumpfile("dump.vcd"); $dumpvars;
end

always @(posedge clk)
    $display("T=%0t | Rep0=0x%02x Rep1=0x%02x Rep2=0x%02x | Fault=%b",
              $time, rep0_out, rep1_out, rep2_out, fault_detected);

initial #20000 $finish;
endmodule