"""
Module for interpreting values of wave field to visuals.

Writes directly to /dev/tty (unbuffered binary) so output works correctly
regardless of how stdout is redirected by shells, IDEs, or multiplexers.
"""
import os
from typing import Final

import icontract

from ripple_sim.wave_field import WaveField

_CRESTS: Final[str] = " ·:+*#@"
_TROUGHS: Final[str] = " ·:+*#@"

_CRESTS_PALETTE: Final[tuple[int, ...]] = (15, 51, 45, 39, 33, 27, 21)
_TROUGHS_PALETTE: Final[tuple[int, ...]] = (15, 153, 111, 69, 63, 57, 56)

_AMPLITUDE_SCALE: Final[float] = 2.5

# need following escape characters for updating the terminal
_RESET:       Final[bytes] = b"\033[0m"
_HIDE_CURSOR: Final[bytes] = b"\033[?25l"
_SHOW_CURSOR: Final[bytes] = b"\033[?25h"
_CLEAR:       Final[bytes] = b"\033[2J\033[H"


def _fg256(n: int) -> str:
    """Short script to convert a color into a string for dev/tty."""
    return f"\033[38;5;{n}m"

def _amplitude_to_cell(amp: float) -> tuple[str, str]:
    """Convert amplitude to corresponding character and colour of terminal representation."""
    letter = _CRESTS if amp >= 0 else _TROUGHS
    palette = _CRESTS_PALETTE if amp >= 0 else _TROUGHS_PALETTE
    level: int = min(int(abs(amp) * _AMPLITUDE_SCALE), len(letter) - 1)

    # the output will be: an escape sequence to set colour, and character that needs to be outputed
    return _fg256(palette[level]), letter[level]

def _renderer_invariant(self: "Renderer") -> bool:
    return self.rows > 0 and self.cols > 0


@icontract.invariant(_renderer_invariant)
class Renderer:

    @icontract.require(lambda rows: rows > 0, "rows must be positive")
    @icontract.require(lambda cols: cols > 0, "cols must be positive")
    def __init__(self, rows: int, cols: int, tty_fd: int | None = None) -> None:
        # tty_fd: an open file descriptor to /dev/tty for writing.
        # If None, the Renderer opens /dev/tty itself.
        self._rows = rows
        self._cols = cols
        self._closed = False

        if tty_fd is not None:
            self._own_fd = True
            self._fd = tty_fd
        else:
            self._fd = os.open("/dev/tty", os.O_WRONLY)
            self._own_fd = True

        _sentinel = ("", "")
        self._shadow: list[tuple[str, str]] = [_sentinel] * (rows * cols)
        self._raw_write(_HIDE_CURSOR + _CLEAR)

    @property
    def rows(self) -> int:
        return self._rows

    @property
    def cols(self) -> int:
        return self._cols

    @icontract.require(
        lambda self, field: field.rows == self._rows and field.cols == self._cols,
        "field dimensions must match renderer viewport",)
    def render(self, field: WaveField) -> None:
        """
        Only changed cells will be rendered, by comparing to
        the last/current version of output (shadow).
        """

        buffer: list[str] = []
        shadow = self._shadow
        rows, cols = self._rows, self._cols

        for r in range(rows):
            for c in range(cols):
                # a - amplitude taken from field
                a: float = field.sample(r, c)
                color, char = _amplitude_to_cell(a)
                idx = c + r * cols

                if shadow[idx] != (color, char):
                    shadow[idx] = (color, char)
                    buffer.append(f"\033[{r+1};{c+1}H{color}{char}")

        if buffer:
            buffer.append("\033[0m") # resetting colour and attributes
            self._raw_write("".join(buffer).encode())

    def close(self) -> None:
        """Restoring the cursor, no matter what fd used."""
        if not self._closed:
            self._raw_write(_RESET + _SHOW_CURSOR)
            if self._own_fd:
                os.close(self._fd)
            self._closed = True

    def _raw_write(self, data: bytes) -> None:
        os.write(self._fd, data)
