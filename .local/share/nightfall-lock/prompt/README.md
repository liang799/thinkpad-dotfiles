# Nightfall for XSecureLock

The installed Nightfall login theme remains owned by SDDM. Run ./sync-theme after changing its QML layout, then ./preview to check preview.png and native.png. The lock view uses the Nightfall landscape and entry components. The account is fixed. XSecureLock accepts keyboard input, so the gold button labels the Enter action.

The XSecureLock saver runs before the authentication UI. Space wakes the prompt. Esc selects the stock auth_x11 helper for the current unlock. Until the first successful Nightfall unlock, an incomplete attempt leaves the stock prompt available on the next attempt.

Use ~/.local/bin/nightfall-prompt with standard or nightfall to change the prompt. With no arguments it reports the selection. This takes effect at the next prompt without restarting xss-lock. The old launcher is also saved as stock-lock.

XSecureLock owns the X11 lock and sends input via its module pipe. Qt Quick renders blank controls offscreen. The overlay draws only feedback and mask dots. The local module talks directly to the packaged /usr/lib/xsecurelock/authproto_pam. Neither the SDDM theme nor Qt receives the password. Never set an authentication command to the preview executable.

Run python -IB test_prompt.py and python -IB test_launcher.py for offline checks. These use synthetic data and do not authenticate a real user. A live test requires Qtile and a real unlock.
