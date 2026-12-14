"""Small QMP driver. Uses a disposable image file and isolated emulated devices."""
import json,os,subprocess,tempfile,time,re
from pathlib import Path

class PC:
    def __init__(self,image,start,display='none'):
        self.tmp=tempfile.TemporaryDirectory()
        self.dir=Path(self.tmp.name).resolve()
        disk=self.dir/'drive.img'
        disk.write_bytes(Path(image).read_bytes())
        self.proc=subprocess.Popen([
            os.environ.get('QEMU','qemu-system-i386'),'-machine','pc','-accel','tcg',
            '-m','16M','-display',display,'-nic','none','-serial','none','-parallel','none',
            '-monitor','none','-qmp','stdio','-no-reboot','-boot','c',
            '-drive',f'if=ide,format=raw,file={disk}',
            '-rtc',f'base=2026-12-14T{start},clock=vm'],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE, text=True)
        self.version=self.receive()['QMP']['version']
        self.cmd('qmp_capabilities')
    def receive(self):
        line=self.proc.stdout.readline()
        if not line: raise EOFError("QEMU stopped")
        return json.loads(line)
    def cmd(self,command,**kw):
        self.proc.stdin.write(json.dumps({'execute':command,'arguments':kw})+'\n')
        self.proc.stdin.flush()
        while True:
            msg=self.receive()
            if "return" in msg:return msg["return"]
            if "error" in msg:raise RuntimeError(msg)
    def hmp(self,line):
        return self.cmd('human-monitor-command',**{'command-line':line})
    def read(self,addr,n):
        f=self.dir/'dump'
        self.cmd('pmemsave',val=addr,size=n,filename=str(f))
        return f.read_bytes()
    def row(self,y):
        return self.read(0xb8000+160*y,160)[::2].decode('cp437').replace(chr(0),' ').strip()
    def key(self,key):
        self.cmd("input-send-event",events=[
          {"type":"key","data":{"down":down,"key":{"type":"qcode","data":key}}}
          for down in (True,False)])
    def text(self,seq,delay=.015):
        for key in seq:
            self.key(key)
            if delay: time.sleep(delay)
    def close(self):
        if self.proc.poll() is None:
            self.cmd('quit')
        self.proc.wait(timeout=5)
        self.tmp.cleanup()
    def __enter__(self):
        return self
    def __exit__(self,*args):
        self.close()
