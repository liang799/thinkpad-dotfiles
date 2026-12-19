"""XSecureLock 1.9 authproto conversation. Only the bundled PAM helper decides."""
import ctypes
import mmap
import os
import re
import select
import subprocess
import time

PAM = '/usr/lib/xsecurelock/authproto_pam'

class StandardPrompt(Exception):
    pass

class Cancel(Exception):
    pass

class Response:
    """Read the locker's stdin directly into a private, locked, non-dumpable page."""
    def __init__(self):
        self.page = mmap.mmap(-1,mmap.PAGESIZE,flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS)
        self.page.madvise(mmap.MADV_DONTDUMP)
        self.page.madvise(mmap.MADV_DONTFORK)
        self.addr = ctypes.c_void_p(ctypes.addressof(ctypes.c_char.from_buffer(self.page)))
        if ctypes.CDLL(None).mlock(self.addr,ctypes.c_size_t(len(self.page))) != 0:
            self.page.close()
            raise StandardPrompt
        self.clear()

    def clear(self):
        ctypes.memset(self.addr,0,len(self.page))
        self.used = self.dots = 0

    def close(self):
        self.clear()
        self.page.close()

    def key(self, fd):
        # One byte at a time, including control keys. Never make a password string.
        with memoryview(self.page).cast('B') as data:
            if self.used >= 2048:
                raise Cancel
            if os.readv(fd,[data[self.used:self.used+1]]) != 1:
                raise Cancel
            byte = data[self.used]
            if byte in (10,13):
                data[self.used]=0
                return True
            if byte == 27:
                raise StandardPrompt
            if byte in (1,21):
                self.clear()
            elif byte in (8,127):
                data[self.used]=0
                while self.used:
                    self.used-=1
                    continuation = data[self.used]&0xc0 == 0x80
                    data[self.used]=0
                    if not continuation:
                        self.dots=max(0,self.dots-1)
                        break
            elif byte >= 32:
                self.used+=1
                if byte&0xc0 != 0x80:
                    self.dots+=1
            else:
                data[self.used]=0
        return False

    def send(self,fd,kind):
        # A single write under PIPE_BUF. No plaintext is passed to the renderer.
        prefix = kind.lower()+b' '+str(self.used).encode('ascii')+b'\n'
        try:
            with memoryview(self.page) as data:
                if os.writev(fd,[prefix,data[:self.used],b'\n']) != len(prefix)+self.used+1:
                    raise Cancel
        finally:
            self.clear()

def receive(pipe):
    header=pipe.readline(32)
    if header==b'':
        return None
    match=re.fullmatch(rb'([PieU]) ([0-9]{1,5})\n',header)
    if not match or int(match[2])>8192:
        raise Cancel
    size=int(match[2])
    body=pipe.read(size)
    if len(body)!=size or pipe.read(1)!=b'\n':
        raise Cancel
    text=' '.join(body.decode('utf-8','replace').split())
    return match[1],text

def prompt(display,buf,hint,notice):
    deadline=time.monotonic()+60
    while True:
        display.events()
        left=deadline-time.monotonic()
        if left <= 0:
            raise Cancel
        message='Caps Lock is on' if display.caps() else notice
        display.draw(buf.dots,hint,message,caret=int(time.monotonic()*2)%2==0)
        ready,_,_=select.select([0,display.fd],[],[],min(.48,left))
        if 0 in ready:
            deadline=time.monotonic()+60
            if buf.key(0):
                return

def authenticate(display):
    buf=Response()
    child=None
    try:
        child=subprocess.Popen([PAM],stdin=subprocess.PIPE,stdout=subprocess.PIPE,close_fds=True)
        notice=''
        submitted=False
        while True:
            request=receive(child.stdout)
            if request is None:
                break
            kind,text=request
            if kind in (b'e',b'i'):
                notice=text[:38]
                display.draw(message=notice,caret=False,pending=True)
                continue
            hint=text.rstrip(': ').strip()[:30] or ('Password' if kind==b'P' else 'Response')
            prompt(display,buf,hint,notice)
            buf.send(child.stdin.fileno(),kind)
            submitted=True
            notice=''
            display.draw(caret=False,pending=True)
        status=child.wait(timeout=5)
        if submitted and status==0:
            return True
        display.draw(message=notice or 'Could not unlock. Try again.',caret=False)
        time.sleep(1.4)
        return False
    finally:
        buf.close()
        if child is not None:
            child.stdin.close()
            child.stdout.close()
            if child.poll() is None:
                try:
                    child.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
