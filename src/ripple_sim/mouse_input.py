import fcntl
import os
import termios
import tty


class MouseEvent:
    row: int  # 0-based
    col: int  # 0-based
    pressed: bool  # True = click, False = motion or release


class MouseInput:
    """
    Module that owns the terminal's raw-mode + mouse-tracking lifecycle.

    Opens /dev/tty directly so it works regardless of how stdout/stdin
    are redirected by the shell, PyCharm, or multiplexers.
    """

    def __init__(self) -> None:
        # Opens /dev/tty for R/W, saves terminal attrs, enters raw mode,
        # enables mouse tracking, sets fd to non-blocking.
        self._tty_fd: int = os.open("/dev/tty", os.O_RDWR | os.O_NOCTTY)
        self._tty_out = os.fdopen(self._tty_fd, "wb", buffering=0, closefd=False)
        self._old_attrs = termios.tcgetattr(self._tty_fd) # saving the current settings
        self._closed = False

        # Enter raw mode on the TTY fd
        tty.setraw(self._tty_fd)

        # Enable SGR extended mouse tracking (button + motion events)
        # \033[?1003h  — report ALL mouse movements (not just when pressed)
        # \033[?1006h  — SGR encoding (handles large terminals)
        self._write("\033[?1003h\033[?1006h")

        # Make the TTY non-blocking so poll() never stalls the render loop
        flags = fcntl.fcntl(self._tty_fd, fcntl.F_GETFL)
        fcntl.fcntl(self._tty_fd, fcntl.F_SETFL, flags | os.O_NONBLOCK)

    def __enter__(self) -> "MouseInput":
        return self

    def __exit__(self, *_) -> None:
        self.close()


    def poll(self) -> MouseEvent | None:
        """
        Non-blocking read of the next mouse event from tty
        Returns None if no event is available this tick
        """

        try:
            data = os.read(self._tty_fd, 64).decode("utf-8", errors="replace")
        except BlockingIOError:
            return None
        except OSError:
            return None

        return _parse_mouse(data)

    def close(self) -> None:
        """
        Disable mouse tracking and restore the terminal
        """
        if not self._closed:
            self._write("\033[?1003l\033[?1006l")
            termios.tcsetattr(self._tty_fd, termios.TCSADRAIN, self._old_attrs)
            os.close(self._tty_fd)
            self._closed = True

    def _write(self, s: str) -> None:
        self._tty_out.write(s.encode())

    @property
    def tty_fd(self) -> int:
        """Expose the tty FD so Renderer can write to it"""
        return self._tty_fd


def _parse_mouse(data: str) -> MouseEvent | None:
    """
    Decodes an escape sequence into a MouseEvent.

    Handles:
      SGR:  \033[<btn;col;rowM  (pressed)  / \033[<btn;col;rowm  (released)
      X10:  \033[Mbxy  (3-byte encoding)
    """
    if not data:
        return None

    # SGR mode: \033[<{btn};{col};{row}M or m
    if data.startswith("\033[<"):
        rest = data[3:]
        terminator = None
        for t in ("M", "m"):
            if t in rest:
                terminator = t
                rest = rest[: rest.index(t)]
                break
        if terminator is None:
            return None
        parts = rest.split(";")
        if len(parts) != 3:
            return None
        try:
            btn, col_1, row_1 = int(parts[0]), int(parts[1]), int(parts[2])
        except ValueError:
            return None

        pressed = terminator == "M"
        # btn 32+ = motion events; we treat those as unpressed moves.
        if btn >= 32:
            pressed = False
        return MouseEvent(row=row_1 - 1, col=col_1 - 1, pressed=pressed)

    # X10 fallback: \033[M followed by 3 raw bytes
    if data.startswith("\033[M") and len(data) >= 6:
        btn = ord(data[3]) - 32
        col = ord(data[4]) - 33
        row = ord(data[5]) - 33
        pressed = (btn & 3) != 3  # 3 = release
        return MouseEvent(row=row, col=col, pressed=pressed)

    # Keyboard: 'q' or Ctrl-C → signal caller via a sentinel.
    if "\x03" in data or "q" in data:
        raise KeyboardInterrupt

    return None
