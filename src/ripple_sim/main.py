"""
Module that orchestrates the operation.
"""

from __future__ import annotations

import os
import shutil
import time

from .mouse_input import MouseInput
from .renderer import Renderer
from .wave_field import WaveField


_FPS:     int   = 30
_FRAME_TIME: float = 1.0 / _FPS


def _tty_write(fd: int, s: str) -> None:
    os.write(fd, s.encode())


def main() -> None:
    cols, rows = shutil.get_terminal_size()
    rows -= 1  # bottom row is for status bar

    field = WaveField(rows, cols)

    # Open a single /dev/tty fd shared by MouseInput and Renderer so all
    # terminal I/O goes through the same channel in the right order
    tty_fd = os.open("/dev/tty", os.O_RDWR | os.O_NOCTTY)

    renderer = Renderer(rows, cols, tty_fd=tty_fd)

    try:
        with MouseInput() as mouse:
            _print_status(tty_fd, rows, cols)
            while True:
                t0 = time.monotonic()

                event = mouse.poll()
                if event is not None and event.pressed:
                    r = max(1, min(event.row, field.rows - 2))
                    c = max(1, min(event.col, field.cols - 2))
                    field.drop(r, c)

                field.step()
                renderer.render(field)

                elapsed = time.monotonic() - t0
                sleep = _FRAME_TIME - elapsed
                if sleep > 0:
                    time.sleep(sleep)

    except KeyboardInterrupt:
        pass
    finally:
        renderer.close()
        _tty_write(tty_fd, "\033[2J\033[HGoodbye.\n")
        os.close(tty_fd)


def _print_status(tty_fd: int, rows: int, cols: int) -> None:
    msg = " Click to drop a ripple  |  q / Ctrl-C to quit "
    _tty_write(tty_fd, f"\033[{rows + 1};1H\033[7m{msg:<{cols}}\033[0m")