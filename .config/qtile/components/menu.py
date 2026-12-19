"""Use the extras grid for layout, hit testing, focus and keyboard navigation."""

import asyncio

from libqtile.utils import create_task
from qtile_extras.popup import PopupGridLayout

import theme


class Menu(PopupGridLayout):
    def __init__(self, qtile, rows, controls, *, width=396, row_height=42, **options):
        super().__init__(
            qtile, rows=rows, cols=12, controls=controls, margin=15,
            width=width, height=30 + rows * row_height, close_on_click=False,
            background=theme.BACKGROUND, border=theme.FOCUS, border_width=1,
            keymap={
                "left": ["Left", "h"], "right": ["Right", "l"],
                "up": ["Up", "k"], "down": ["Down", "j"],
                "select": ["Return", "KP_Enter"], "step": ["Tab"], "close": ["Escape"],
            },
            **options,
        )

    def show(self, **options):
        super().show(**options)
        if self.qtile.core.name == "x11":
            # Draw again after X maps the window, including when opened via IPC.
            self.qtile.call_soon(self.draw)

    def _place_control(self, control):
        # Leave a small gutter between adjacent buttons in the extras grid.
        super()._place_control(control)
        control.offsetx += 3
        control.offsety += 3
        control.width -= 6
        control.height -= 6

    def kill(self):
        if self.finalized:
            return
        if self._autohide_timer:
            self._autohide_timer.cancel()
        super().kill()
        window = self.qtile.current_window
        if self.qtile.core.name == "x11" and window and window.wid in self.qtile.windows_map:
            window.focus(False)


class LiveMenu(Menu):
    """Serialize status reads and button actions. Stop polling when dismissed."""

    interval = 5
    task = None
    pending = None

    def show(self, **options):
        super().show(**options)
        self.wake = asyncio.Event()
        self.task = create_task(self.watch())

    def update_controls(self, **updates):
        super().update_controls(**updates)
        # The Wayland drawer replaces the entire buffer on each update.
        if self.qtile.core.name == "wayland":
            self.draw()
        else:
            self.qtile.core.flush()

    def request(self, action):
        if not self.pending:
            self.pending = action
            self.wake.set()

    async def watch(self):
        while not self.finalized:
            action = self.pending
            self.wake.clear()
            await self.refresh(action)
            if action == self.pending:
                self.pending = None
            try:
                await asyncio.wait_for(self.wake.wait(), self.interval)
            except TimeoutError:
                pass

    def finalize(self):
        if self.task:
            self.task.cancel()
        super().finalize()
