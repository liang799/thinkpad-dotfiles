"""Exit 42 only for a complete, approved conversation. Errors use auth_x11."""
import os
import resource
import signal
import stat
import sys
from pathlib import Path

resource.setrlimit(resource.RLIMIT_CORE,(0,0))
if not stat.S_ISFIFO(os.fstat(0).st_mode) or not os.environ.get('XSCREENSAVER_WINDOW'):
    sys.exit(41)
sys.path.insert(0,str(Path(__file__).resolve().parent))
from conversation import authenticate, StandardPrompt, Cancel
from view import Display

def main():
    display=None
    try:
        display=Display()
        return 42 if authenticate(display) is True else 41
    except Cancel:
        return 41
    except StandardPrompt:
        return 43
    except Exception:
        # Do not record user input, PAM text, or exceptions in session logs.
        print('Nightfall UI unavailable. Using the standard prompt.',file=sys.stderr)
        return 43
    finally:
        if display is not None:
            display.close()

if __name__=='__main__':
    signal.alarm(300)
    os._exit(main())
