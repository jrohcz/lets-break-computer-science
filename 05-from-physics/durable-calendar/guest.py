"""A fresh PC per boot. Only a designated 13-byte region is carried over."""
import os, subprocess, sys, tempfile
from pathlib import Path
from time import monotonic,sleep
from medium import provision

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'live-calendar'))
from pc import PC

NV = 0x5000
TRIP = 0x5020
STOPPED = 0x5021


class Guest(PC):
    def __init__(self, medium=None, start='11:51:01', trip=0, display='none'):
        data=provision() if medium is None else medium
        assert len(data)==13 and 0<=trip<=15
        self.tmp=tempfile.TemporaryDirectory()
        self.dir=Path(self.tmp.name).resolve()
        name='cut' if trip else 'durable'
        self.image=(ROOT/f'{name}.bin').read_bytes()
        self.syms={t[2]:0x7c00+int(t[0],16) for t in (line.split() for line in
                   (ROOT/f'{name}.sym').read_text().splitlines()) if t[1] in ('T','t')}
        disk=self.dir/'boot.img'
        disk.write_bytes(self.image)
        self.ram=self.dir/'memory'
        with self.ram.open('wb') as f:
            f.truncate(16<<20)
            f.seek(NV)
            f.write(data)
            f.seek(TRIP)
            f.write(bytes([trip,0]))
        self.proc=subprocess.Popen([
            os.environ.get('QEMU','qemu-system-i386'),
            '-object',f'memory-backend-file,size=16M,id=ram,mem-path={self.ram},share=on',
            '-machine','pc,memory-backend=ram','-accel','tcg','-m','16M',
            '-display',display,'-nic','none','-serial','none','-parallel','none',
            '-monitor','none','-qmp','stdio','-no-reboot','-boot','c',
            '-drive',f'if=ide,format=raw,file={disk},snapshot=on',
            '-rtc',f'base=2026-12-14T{start},clock=vm'],
            env={**os.environ,'TMPDIR':str(self.dir)},stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        self.version=self.receive()['QMP']['version']
        self.cmd('qmp_capabilities')

    def stored(self):
        with self.ram.open('rb') as f:
            f.seek(NV)
            return f.read(13)

    def cut(self):
        # Abrupt termination of this test's own disposable emulator.
        self.proc.kill()
        self.proc.wait(timeout=5)
        return self.stored()

    def sleeping(self, where='idle'):
        regs=self.hmp('info registers').lower()
        return f"eip={self.syms[where]+1:08x}" in regs and 'hlt=1' in regs

    def wait(self, cond, timeout=8):
        limit=monotonic()+timeout
        while monotonic()<limit:
            if cond():
                return
            sleep(.015)
        raise TimeoutError((self.row(12),self.row(14),self.row(15),
                            self.read(NV,13).hex(),self.hmp('info registers')[:240]))

    def ready(self):
        self.wait(self.sleeping)
        assert self.stored()==self.read(NV,13)
