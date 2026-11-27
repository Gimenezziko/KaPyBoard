"""Terminal abstraction and ANSI Canvas drawing engine for KaPyBoard."""
import os
import shutil
import sys
import time

IS_WIN = os.name == "nt"
if IS_WIN:
    import msvcrt
else:
    import select
    import termios
    import tty

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
REVERSE = "\x1b[7m"
CYAN = "\x1b[96m"
RED = "\x1b[91m"
GRAY = "\x1b[90m"
GREEN = "\x1b[92m"


def truncate(text, max_length):
    """Truncate text to at most max_length characters using ASCII dots."""
    if max_length <= 0:
        return ""
    if len(text) <= max_length:
        return text
    return text[:max_length] if max_length <= 3 else text[:max_length - 3] + "..."


class Canvas:
    """A 2D character buffer for atomic, flicker-free terminal drawing."""

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.cells = [[(" ", "")] * width for _ in range(height)]

    def put(self, x, y, text, style=""):
        if 0 <= y < self.height:
            for i, ch in enumerate(text):
                if 0 <= x + i < self.width:
                    self.cells[y][x + i] = (ch, style)

    def center(self, y, text, style="", x=0, width=None):
        w = self.width if width is None else width
        self.put(x + max(0, (w - len(text)) // 2), y, text, style)

    def clear(self, x, y, width, height):
        for row in range(y, min(self.height, y + height)):
            self.put(x, row, " " * width)

    def box(self, x, y, width, height, style="", title="", title_style=None):
        if width < 2 or height < 2:
            return
        self.put(x, y, "┌" + "─" * (width - 2) + "┐", style)
        for row in range(y + 1, y + height - 1):
            self.put(x, row, "│", style)
            self.put(x + width - 1, row, "│", style)
        self.put(x, y + height - 1, "└" + "─" * (width - 2) + "┘", style)
        if title and width > 6:
            self.put(x + 2, y, f" {truncate(title, width - 6)} ", style if title_style is None else title_style)

    def render(self):
        lines = []
        for row_index, row in enumerate(self.cells):
            parts, current_style = [], None
            for ch, style in row:
                if style != current_style:
                    parts.append(RESET + style)
                    current_style = style
                parts.append(ch)
            lines.append(f"\x1b[{row_index + 1};1H" + "".join(parts) + RESET)
        return "".join(lines)


class Terminal:
    """Manages raw terminal mode, alternate screen buffers, and input parsing."""

    def __enter__(self):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
        if IS_WIN:
            os.system("")
        else:
            self.fd = sys.stdin.fileno()
            self.old = termios.tcgetattr(self.fd)
            tty.setcbreak(self.fd)
        sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        sys.stdout.flush()
        return self

    def __exit__(self, *args):
        sys.stdout.write(RESET + "\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()
        if not IS_WIN:
            termios.tcsetattr(self.fd, termios.TCSADRAIN, self.old)
        return False

    def canvas(self):
        """Fit the current terminal window screen size."""
        size = shutil.get_terminal_size((80, 24))
        return Canvas(size.columns, size.lines)

    def draw(self, canvas):
        sys.stdout.write(canvas.render())
        sys.stdout.flush()

    def _ready(self, timeout):
        if IS_WIN:
            end = time.time() + timeout
            while time.time() < end:
                if msvcrt.kbhit():
                    return True
                time.sleep(0.02)
            return msvcrt.kbhit()
        return bool(select.select([self.fd], [], [], timeout)[0])

    def key(self):
        while True:
            if self._ready(0.15):
                return self._read()

    def _read(self):
        if IS_WIN:
            ch = msvcrt.getwch()
            if ch in ("\x00", "\xe0"):
                code = msvcrt.getwch()
                return {"H": "UP", "P": "DOWN", "K": "LEFT", "M": "RIGHT"}.get(code, "OTHER")
            if ch in ("\r", "\n"):
                return "ENTER"
            if ch == "\x1b":
                return "ESC"
            if ch in ("\x08", "\x7f"):
                return "BACKSPACE"
            if ch == "\x03":
                raise KeyboardInterrupt
            return ch
        raw = os.read(self.fd, 1)
        if not raw:
            raise KeyboardInterrupt
        ch = raw.decode("latin-1")
        if ch == "\x1b":
            if select.select([self.fd], [], [], 0.05)[0]:
                seq = os.read(self.fd, 2).decode("latin-1")
                if len(seq) == 2 and seq[0] in "[O":
                    return {"A": "UP", "B": "DOWN", "C": "RIGHT", "D": "LEFT"}.get(seq[1], "OTHER")
                return "OTHER"
            return "ESC"
        if ch in ("\r", "\n"):
            return "ENTER"
        if ch in ("\x7f", "\x08"):
            return "BACKSPACE"
        if ch == "\x03":
            raise KeyboardInterrupt
        return "OTHER" if ord(ch) >= 0x80 else ch
