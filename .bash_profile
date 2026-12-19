#
# ~/.bash_profile
#

[[ -f ~/.bashrc ]] && . ~/.bashrc

# Start Qtile after a local console login. Other consoles remain available.
if [[ ${XDG_SESSION_TYPE:-tty} == tty && -z ${DISPLAY:-} && -z ${WAYLAND_DISPLAY:-} && $(tty) == /dev/tty1 && -x /usr/bin/startx ]]; then
    exec /usr/bin/startx
fi
