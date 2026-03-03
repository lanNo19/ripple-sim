import icontract
import array


class WaveField:
    # physics engine
    # invariance: rows, cols = const

    @icontract.require(lambda rows: rows > 0)
    @icontract.require(lambda cols: cols > 0)
    def __init__(self, rows: int, cols: int) -> None:
        self.rows = rows
        self.cols = cols


    # queries

    # following functions are interfaces, to verify that the size of the grid is correct in wave engine
    @property
    def rows(self) -> int:
        return self.rows

    @property
    def cols(self) -> int:
        return self.cols

    # also, other modules need to know amplitudes of waves at exact positions, which is sample
    @icontract.require(lambda row: 0 < row < self.rows)
    @icontract.require(lambda col: 0 < col < self.cols)
    @icontract.ensure(lambda amplitude: amplitude == cur_field[col + row*cols])
    def sample(self, row: int, col: int) -> float:

    # commands

    # need a function to drop a droplet of water, and update energy where user wants to
    @icontract.require(lambda row: 0 < row < self.rows)
    @icontract.require(lambda col: 0 < col < self.cols)
    def drop(self, row: int, col: int) -> None:

    # need to update the grid in time
    def step(self) -> None: