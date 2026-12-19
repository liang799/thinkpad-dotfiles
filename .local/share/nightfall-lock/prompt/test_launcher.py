"""Use an isolated scratch tree with stand-ins. No session, PAM or real passwords."""
import os, tempfile, subprocess as sp
from pathlib import Path
with tempfile.TemporaryDirectory() as home:
    root=Path(home)
    path=root/'.local/share/nightfall-lock/prompt'
    path.mkdir(parents=True)
    shell=Path('auth_nightfall').read_text()
    # Verify fail-closed control flow for all three result paths in isolation.
    shell=shell.replace('/usr/lib/xsecurelock/auth_x11',str(root/'standard')).replace('/usr/bin/python -I -B "$base/main.py"',str(root/'ui'))
    for name,source in [('launcher',shell),('standard','#!/bin/sh\nexit 8\n'),('ui','#!/bin/sh\nexit "$SIMULATE"\n')]:
        (root/name).write_text(source)
        (root/name).chmod(0o700)
    def check(code,want):
        ret=sp.run([root/'launcher'],env=dict(os.environ,HOME=home,XSCREENSAVER_WINDOW='1',SIMULATE=str(code)),input=b'').returncode
        assert ret==want,(ret,want)
    check(41,1)
    check(41,8)
    (path/'first-attempt').rmdir()
    check(43,8)
    check(0,8)
    check(42,0)
    check(41,1)
    check(43,8)
    (path/'use-standard').touch()
    check(42,8)
    print('Native fallback, cancellation, verified unlock and opt-out paths passed')
