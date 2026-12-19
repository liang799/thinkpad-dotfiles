"""Offline UI and authproto tests. No X server, PAM or real credentials."""
import os, io, sys, unittest
from pathlib import Path
from unittest.mock import patch, Mock
sys.path.insert(0,str(Path(__file__).resolve().parent))
import conversation as auth, view

class Tests(unittest.TestCase):
    def test_input(self):
        buf=auth.Response()
        try:
            r,w=os.pipe()
            self.addCleanup(os.close,r)
            self.addCleanup(os.close,w)
            for data,expected in [(b'Z\x15OK',b'OK'),('Zé\x7f'.encode(),b'Z'),('♥'.encode(),'♥'.encode()),(b'\x7f',b'')]:
                os.write(w,data+b'\r')
                for ch in data:self.assertFalse(buf.key(r))
                self.assertTrue(buf.key(r))
                self.assertEqual(buf.dots,len(expected.decode()))
                buf.send(w,b'P')
                self.assertEqual(buf.used,0)
                self.assertFalse(any(memoryview(buf.page).cast('B')))
                self.assertEqual(os.read(r,1000),b'p '+str(len(expected)).encode()+b'\n'+expected+b'\n')
            os.write(w,b'\x1b')
            with self.assertRaises(auth.StandardPrompt):buf.key(r)
        finally:buf.close()

    def test_protocol(self):
        self.assertEqual(auth.receive(io.BytesIO(b'P 9\nPassword:\n')),(b'P','Password:'))
        for invalid in (b'P 20\nShort\n',b'i 9\n',b'A 0\n\n',b'e -2\n',b'P 9999999\n',b'P 2\nxy!'):
            with self.assertRaises(auth.Cancel):auth.receive(io.BytesIO(invalid))

    def simulated(self,reply,exitcode):
        proc=Mock()
        proc.stdout=io.BytesIO(reply)
        proc.stdin=open(os.devnull,'wb')
        proc.wait.return_value=exitcode
        with patch.object(auth.subprocess,'Popen',return_value=proc) as launch, patch.object(auth,'prompt'), patch.object(auth.time,'sleep'):
            ok=auth.authenticate(Mock())
            self.assertEqual(launch.call_args.args[0],['/usr/lib/xsecurelock/authproto_pam'])
            return ok

    def test_success_only_after_approved_response(self):
        req=b'P 9\nPassword:\n'
        self.assertTrue(self.simulated(req,0))
        self.assertTrue(self.simulated(b'i 2\nHi\n'+req+req,0))
        self.assertFalse(self.simulated(req+b'e 2\nNo\n',1))
        self.assertFalse(self.simulated(req,-9))
        self.assertFalse(self.simulated(b'',0))
        self.assertFalse(self.simulated(b'i 2\nHi\n',0))
        with self.assertRaises(auth.Cancel):self.simulated(b'P 5\n',0)

    def test_cancel(self):
        with patch.object(auth.select,'select',return_value=([],[],[])),patch.object(auth.time,'monotonic',side_effect=[0.,65.]):
            with self.assertRaises(auth.Cancel):auth.prompt(Mock(),Mock(),'Password','')

    def test_xcb_calls(self):
        # Exercise the actual installed xcffib serialization with a simulated transport.
        import xcffib.xproto as X
        core=X.xprotoExtension(Mock())
        core.send_request=Mock()
        core.ConfigureWindowChecked(30,X.ConfigWindow.X|X.ConfigWindow.Y|X.ConfigWindow.Width|X.ConfigWindow.Height,[0,0,2160,1350])
        core.ChangeWindowAttributesChecked(30,X.CW.EventMask,[X.EventMask.Exposure|X.EventMask.StructureNotify])
        core.MapWindowChecked(30)
        self.assertEqual(core.send_request.call_count,3)

    def test_qml(self):
        art=view.Artwork(2160,1350)
        self.assertEqual((art.x,art.w,art.h),(259,342,50))
        surface=view.cairo.ImageSurface(view.cairo.FORMAT_RGB24,2160,1350)
        art.paint(surface,5,message='Caps Lock is on')
        art.paint(surface,pending=True)
        art.paint(surface,message='Could not unlock. Try again.')
        self.assertEqual(art.submit-art.y,62)

if __name__=='__main__':unittest.main()
