import asyncio
import os
import re
import tempfile
import subprocess
import random
import shutil
from typing import Callable, Any

VLOG_DIR = os.path.join(os.path.dirname(__file__), 'verilog')
VCD_PATH = os.path.join(tempfile.gettempdir(), 'dump.vcd')
LOG_PATH = os.path.join(tempfile.gettempdir(), 'sim.log')

# Check if iverilog is available
IVERILOG_AVAILABLE = shutil.which('iverilog') is not None


class IverilogDriver:
    def __init__(self, on_log_line: Callable[[dict], Any]):
        self.on_log_line = on_log_line
        self.proc = None
        self.reader_task = None
        self._running = False
        self._fault_injected = False
        self._time = 0

    async def start(self):
        self._running = True
        self._time = 0
        
        if IVERILOG_AVAILABLE:
            await self._start_iverilog()
        else:
            # Demo mode - simulate data
            print("iverilog not found - running in DEMO mode")
            self.reader_task = asyncio.create_task(self._demo_reader())

    async def _start_iverilog(self):
        """Start real iverilog simulation"""
        sv_files = [f for f in os.listdir(VLOG_DIR) if f.endswith(('.v', '.sv'))]
        if not sv_files:
            raise FileNotFoundError(f"No Verilog files found in {VLOG_DIR}")
        
        cmd = ['iverilog', '-g2012', '-o', 'fault_sim'] + sv_files
        
        result = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: subprocess.run(cmd, cwd=VLOG_DIR, capture_output=True, text=True)
        )
        
        if result.returncode != 0:
            raise RuntimeError(f"iverilog compile failed: {result.stderr}")
        
        self.proc = subprocess.Popen(
            ['vvp', 'fault_sim'],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            cwd=VLOG_DIR,
            bufsize=1,
            universal_newlines=True
        )
        self.reader_task = asyncio.create_task(self._reader())

    async def _demo_reader(self):
        """Demo mode - generate simulated TMR data"""
        base_value = 128
        try:
            while self._running:
                self._time += 10  # 10ns per sample
                
                # Generate TMR replicated values
                if self._fault_injected:
                    # One replica has wrong value (simulating SEU)
                    r0 = base_value + random.randint(-2, 2)
                    r1 = random.randint(0, 255)  # Corrupted!
                    r2 = base_value + random.randint(-2, 2)
                    fault = 1
                else:
                    # All replicas match (healthy)
                    r0 = base_value + random.randint(-2, 2)
                    r1 = base_value + random.randint(-2, 2)
                    r2 = base_value + random.randint(-2, 2)
                    fault = 0
                
                # Slowly drift the base value
                base_value = max(10, min(245, base_value + random.randint(-1, 1)))
                
                d = {
                    't': self._time,
                    'r0': r0,
                    'r1': r1,
                    'r2': r2,
                    'f': bool(fault)
                }
                self.on_log_line(d)
                
                await asyncio.sleep(0.05)  # 50ms between samples
        except asyncio.CancelledError:
            pass

    async def _reader(self):
        """Read from real iverilog process"""
        rex = re.compile(
            r"T=(\d+)\s*\|\s*Rep0=0x([0-9a-fA-F]+)\s*Rep1=0x([0-9a-fA-F]+)\s*Rep2=0x([0-9a-fA-F]+)\s*\|\s*Fault=(\d)"
        )
        loop = asyncio.get_event_loop()
        
        def read_line():
            try:
                return self.proc.stdout.readline()
            except:
                return None
        
        try:
            while self._running and self.proc.poll() is None:
                line = await loop.run_in_executor(None, read_line)
                if not line:
                    await asyncio.sleep(0.01)
                    continue
                
                try:
                    with open(LOG_PATH, 'a') as f:
                        f.write(line)
                except:
                    pass
                
                m = rex.search(line)
                if m:
                    d = {
                        't': int(m[1]),
                        'r0': int(m[2], 16),
                        'r1': int(m[3], 16),
                        'r2': int(m[4], 16),
                        'f': bool(int(m[5]))
                    }
                    self.on_log_line(d)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            print(f"Reader error: {e}")

    async def icap_write(self, frame: int, data: int):
        """Inject fault (or write ICAP command for real simulation)"""
        if IVERILOG_AVAILABLE:
            icap_file = os.path.join(VLOG_DIR, 'icap_cmd.txt')
            with open(icap_file, 'w') as f:
                f.write(f'WRITE {frame} {data:x}\n')
        else:
            # Demo mode - toggle fault injection
            self._fault_injected = True
            print(f"Demo: Fault injected (frame={frame}, data={data:x})")

    async def heal(self):
        """Heal/clear fault"""
        self._fault_injected = False
        print("Demo: Fault healed")

    async def stop(self):
        self._running = False
        if self.reader_task:
            self.reader_task.cancel()
            try:
                await self.reader_task
            except asyncio.CancelledError:
                pass
        if self.proc:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=5)
            except:
                self.proc.kill()
            self.proc = None