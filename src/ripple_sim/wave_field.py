"""
Module responsible for wave physics.

Discrete wave equation (2-D):
    u[t+1] = 2*u[t] - u[t-1]
           + c²·dt²/dx² · (∇²u[t])
           - damping·(u[t] - u[t-1])

     ∇²u (Laplacian) - uses a standard 5-point stencil
"""
from typing import Final

import icontract
import array

#region physical constants

_C: Final[float] = 0.35  # wave speed, keep it < 0.5 for stability
_DAMPING: Final[float] = 0.012  # energy loss per step
_DROP_AMPLITUDE: Final[float] = 6.0  # how hard a click pushes the field

#endregion

#region helper functions

def _wave_field_invariant(self: "WaveField") -> bool:
    """Function for class invariant"""
    return self.rows > 0 and self.cols > 0

def _make_grid(rows: int, cols: int) -> array.array:
    """Flat row-major float array initialised to zero."""
    return array.array("f", bytes(4 * rows * cols))

#endregion


@icontract.invariant(_wave_field_invariant)
class WaveField:
    """
    Class that encapsulates a wave field, by using three flat arrays for
    representation of wave at 3 times: current, previous step, next step.
    """

    @icontract.require(lambda rows: rows >= 4, "rows must be ≥ 4")
    @icontract.require(lambda cols: cols >= 4, "cols must be ≥ 4")
    def __init__(self, rows: int, cols: int) -> None:
        self._rows = rows
        self._cols = cols

        # three array representation of field in different times
        self._u0: array.array = _make_grid(rows, cols) # u(t)
        self._u1: array.array = _make_grid(rows, cols) # u(t-1)
        self._u2: array.array = _make_grid(rows, cols) # u(t+1)

    #region queries

    @property
    def rows(self) -> int:
        return self._rows

    @property
    def cols(self) -> int:
        return self._cols

    @icontract.require(lambda self, row, col: 0 <= row < self.rows)
    @icontract.require(lambda self, row, col: 0 <= col < self.cols)
    def sample(self, row: int, col: int) -> float:
        """
        Returns the wave amplitude at row and col position.
        """
        return self._u0[col + row*self._cols]

    #endregion

    #region commands

    @icontract.require(
        lambda self, row, col: 0 < row < self.rows - 1,
        "drop row must be strictly inside boundary",
    )
    @icontract.require(
        lambda self, row, col: 0 < col < self.cols - 1,
        "drop col must be strictly inside boundary",
    )
    def drop(self, row: int, col: int) -> None:
        """
        Inject a disturbance at (row, col).
        Postcondition: amplitude at the drop site is non-zero.
        """
        id: int = col + row*self._cols
        self._u0[id] += _DROP_AMPLITUDE

        # affects immediate neighbours
        for nr, nc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            self._u0[(row + nr) * self._cols + (col + nc)] += _DROP_AMPLITUDE / 2

    def step(self) -> None:

        rows, cols = self._rows, self._cols
        u0, u1, u2 = self._u0, self._u1, self._u2
        c2: float = _C * _C
        d: float = _DAMPING

        for r in range(1, self._rows - 1):
            base = r * cols

            for c in range(1, self._cols - 1):
                id = base + c

                laplacian = ( u0[id - cols] + u0[id + cols] + u0[id - 1] + u0[id + 1] - 4.0 * u0[id])
                u2[id] = (2 - d) * u0[id] - (1 - d) * u1[id] + c2 * laplacian

        # Rotate buffers: u1 ← u0 ← u2
        self._u0, self._u1 = self._u2, self._u0
        self._u2 = u1
