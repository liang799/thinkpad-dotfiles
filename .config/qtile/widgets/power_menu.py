"""Lock and suspend directly. Require a second choice before ending a session."""

from functools import partial

import theme
from components.button import button, header, label
from components.icon import icon
from components.menu import Menu
from services import power

ACTIONS = {
    "lock": ("Lock Screen", "", theme.CYAN),
    "sleep": ("Sleep", "", theme.PURPLE),
    "logout": ("Log Out", "", theme.TEXT),
    "reboot": ("Restart", "", theme.YELLOW),
    "poweroff": ("Power Off", "", theme.RED),
}
QUESTIONS = {
    "logout": ("Log out of Qtile?", "Your apps will close and the login screen will appear."),
    "reboot": ("Restart this computer?", "Your apps will close and the computer will restart."),
    "poweroff": ("Power off this computer?", "Your apps will close and the computer will shut down."),
}


class PowerMenu(Menu):
    def __init__(self, qtile, confirm):
        controls = header("Power & session", self.kill)
        for row, (action, (title, symbol, color)) in enumerate(ACTIONS.items(), 1):
            if action in QUESTIONS:
                title += "…"
                callback = partial(confirm, action)
            else:
                callback = partial(self.run, action)
            if action == "lock":
                title += f'      <span size="small" foreground="{theme.SUBTLE}">Super + Shift + X</span>'
            text = f"   {icon(symbol, color, 19)}    {title}"
            controls.append(button(
                text, row, callback, markup=True, align="left", fill=theme.BACKGROUND,
                color=theme.RED if action == "poweroff" else theme.TEXT,
            ))

        super().__init__(qtile, 6, controls, width=336, row_height=46, hide_on_timeout=30)

    def run(self, action):
        self.kill()
        self.qtile.run_in_executor(power.run, action)


class Confirmation(Menu):
    def __init__(self, qtile, action):
        self.action = action
        title, detail = QUESTIONS[action]
        text, symbol, color = ACTIONS[action]
        controls = [
            label(icon(symbol, color, 20) + "   " + title, 0, size=20, bold=True, markup=True),
            label(detail, 1, size=15),
            label("Save any open work before continuing.", 2, size=15, color=theme.SUBTLE),
            button("Cancel", 3, self.kill, span=6, color=theme.TEXT, bold=True),
            button(text, 3, self.accept, col=6, span=6, color=theme.SURFACE,
                   fill=color, foreground_highlighted=theme.TEXT, bold=True),
        ]
        super().__init__(qtile, 4, controls, width=474, row_height=45, initial_focus=0, hide_on_timeout=30)

    def accept(self):
        if self.finalized:
            return
        self.kill()
        if self.action == "logout":
            self.qtile.shutdown()
        else:
            self.qtile.run_in_executor(power.run, self.action)
