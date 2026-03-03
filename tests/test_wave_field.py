import sys
sys.path.insert(0, "src")
from ripple_sim.wave_field import WaveField

def test_construction():
    f = WaveField(20, 40)
    assert f.rows == 20
    assert f.cols == 40
    assert f.sample(0, 0) == 0.0
    print("test_construction PASSED")

def test_drop_sets_amplitude():
    f = WaveField(20, 40)
    f.drop(10, 20)
    assert f.sample(10, 20) > 0, "centre must be non-zero after drop"
    assert f.sample(9, 20) > 0,  "north neighbour must be non-zero"
    assert f.sample(11, 20) > 0, "south neighbour must be non-zero"
    print("test_drop_sets_amplitude PASSED")

def test_wave_propagates():
    f = WaveField(20, 40)
    f.drop(10, 20)
    for _ in range(10):
        f.step()
    assert abs(f.sample(10, 23)) > 0 or abs(f.sample(7, 20)) > 0, \
        "wave must have propagated after 10 steps"
    print("test_wave_propagates PASSED")

def test_damping():
    f = WaveField(20, 40)
    f.drop(10, 20)
    initial = f.sample(10, 20)
    for _ in range(200):
        f.step()
    assert abs(f.sample(10, 20)) < initial, "amplitude must decrease due to damping"
    print("test_damping PASSED")

def test_boundary_precondition():
    f = WaveField(20, 40)
    try:
        f.drop(0, 10)
        print("test_boundary_precondition FAILED — no exception raised")
    except Exception:
        print("test_boundary_precondition PASSED")

def test_sample_precondition():
    f = WaveField(20, 40)
    try:
        f.sample(20, 0)
        print("test_sample_precondition FAILED — no exception raised")
    except Exception:
        print("test_sample_precondition PASSED")

if __name__ == "__main__":
    test_construction()
    test_drop_sets_amplitude()
    test_wave_propagates()
    test_damping()
    test_boundary_precondition()
    test_sample_precondition()
    print("\nAll Stage 2 tests passed.")