"""Render the Qt Quick frame without exposing the authentication pipe to Qt."""
import math
import os
import pwd
import re
import subprocess
import tempfile
import time
from pathlib import Path

import xcffib
import xcffib.xproto as X
import cairocffi as cairo
from cairocffi.xcb import XCBSurface

HERE = Path(__file__).resolve().parent

class Artwork:
    def __init__(self, width, height):
        self.width, self.height = width, height
        account = pwd.getpwuid(os.getuid()).pw_name
        env = dict(os.environ, QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software",
                   QT_SCALE_FACTOR="1", QT_FORCE_STDERR_LOGGING="1", QML_DISABLE_DISK_CACHE="1")
        env.pop('XSCREENSAVER_WINDOW', None)
        env.pop('XSS_SLEEP_LOCK_FD', None)
        # The only file is public decoration with the entry still empty.
        with tempfile.TemporaryDirectory() as tmp:
            art = Path(tmp) / 'surface.png'
            result = subprocess.run(
                ['/usr/bin/qml6', str(HERE / 'Nightfall.qml'), '--',
                 str(width), str(height), account, str(art)],
                env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE, timeout=4, check=True)
            match = re.search(rb'NIGHTFALL (\d+) (\d+) (\d+) (\d+) (\d+)', result.stderr)
            if not match:
                raise RuntimeError('Missing QML layout')
            self.x,self.y,self.w,self.h,self.submit = map(int,match.groups())
            self.frame = cairo.ImageSurface.create_from_png(str(art))
        if (self.frame.get_width(),self.frame.get_height()) != (width,height):
            raise RuntimeError('Unexpected frame geometry')

    def paint(self, surface, count=0, hint='Password', message='', caret=True, pending=False):
        ctx = cairo.Context(surface)
        ctx.set_source_surface(self.frame)
        ctx.paint()
        x,y = self.x+16,self.y+self.h/2
        def label(value, left, mid, size, rgb):
            ctx.select_font_face("Adwaita Sans")
            ctx.set_font_size(size)
            ctx.set_source_rgb(*(c/255 for c in bytes.fromhex(rgb)))
            ascent,descent,*_ = ctx.font_extents()
            ctx.move_to(left, round(mid+(ascent-descent)/2))
            ctx.show_text(value)
        ctx.save()
        ctx.rectangle(x-2,self.y+2,self.w-29,self.h-4)
        ctx.clip()
        if pending:
            label('Checking…', x, y, 17, 'ffdbaf')
        elif count:
            ctx.set_source_rgb(1,1,1)
            for i in range(min(count,(self.w-36)//10)):
                ctx.new_sub_path()
                ctx.arc(x+4+i*10,y,3,0,math.tau)
            ctx.fill()
        else:
            label(hint, x+1, y, 17, 'bdc9df')
        if caret and not pending:
            ctx.set_source_rgb(1,.86,.69)
            ctx.rectangle(x-1+min(count,(self.w-36)//10)*10,y-10,1.5,20)
            ctx.fill()
        ctx.restore()
        if message:
            label(message, self.x, self.submit+73, 15, 'ffdbaf')
        surface.flush()

class Display:
    def __init__(self):
        self.window = int(os.environ['XSCREENSAVER_WINDOW'],0)
        self.conn = xcffib.connect()
        core = self.conn.core
        parent = core.QueryTree(self.window).reply().parent
        geom = core.GetGeometry(parent).reply()
        self.shape = (geom.width,geom.height)
        if geom.width<640 or geom.height<500:
            raise RuntimeError('Use standard prompt on small screens')
        attrs = core.GetWindowAttributes(self.window).reply()
        visual = next(v for s in self.conn.get_setup().roots for d in s.allowed_depths
                      for v in d.visuals if v.visual_id==attrs.visual)
        self.art=Artwork(*self.shape)
        mask=X.ConfigWindow.X|X.ConfigWindow.Y|X.ConfigWindow.Width|X.ConfigWindow.Height
        core.ConfigureWindowChecked(self.window,mask,[0,0,*self.shape]).check()
        core.ChangeWindowAttributesChecked(self.window,X.CW.EventMask,
            [X.EventMask.Exposure | X.EventMask.StructureNotify]).check()
        self.surface=XCBSurface(self.conn,self.window,visual,*self.shape)
        self.minute=int(time.time()/60)
        self.fd=self.conn.get_file_descriptor()
        core.MapWindowChecked(self.window).check()
        self.draw()

    def draw(self,*args,**kwargs):
        if int(time.time()/60)!=self.minute:
            self.art=Artwork(*self.shape)
            self.minute=int(time.time()/60)
        self.art.paint(self.surface,*args,**kwargs)
        self.conn.flush()

    def events(self):
        while (event:=self.conn.poll_for_event()) is not None:
            if isinstance(event,X.ConfigureNotifyEvent) and (event.width,event.height)!=self.shape:
                raise RuntimeError('Display configuration changed')
            if isinstance(event,X.DestroyNotifyEvent):
                raise RuntimeError('Prompt closed')

    def caps(self):
        return bool(self.conn.core.GetKeyboardControl().reply().led_mask & 1)

    def close(self):
        self.surface.finish()
        self.conn.disconnect()
