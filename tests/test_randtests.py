"""Validation against published NIST SP 800-22 worked examples and scipy."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np, pytest
from scipy.stats import chisquare
import randtests as rt

def b(s): return np.array([int(c) for c in s], dtype=np.uint8)

def test_monobit_nist_example():            # NIST SP 800-22 sec 2.1.8: p = 0.527089
    assert rt.monobit(b("1011010101"))["p"] == pytest.approx(0.527089, abs=1e-5)

def test_runs_nist_example():               # NIST SP 800-22 sec 2.3.8: p = 0.147232
    assert rt.runs(b("1001101011"))["p"] == pytest.approx(0.147232, abs=1e-5)

def test_chi2_matches_scipy():
    data = np.random.default_rng(0).integers(0, 256, 100000, dtype=np.uint8).tobytes()
    ref = chisquare(np.bincount(np.frombuffer(data, np.uint8), minlength=256))
    assert rt.chi_square_bytes(data)["p"] == pytest.approx(ref.pvalue, rel=1e-9)

def test_perfect_counter_has_stat_zero():
    assert rt.chi_square_bytes(bytes(range(256)) * 100)["stat"] == 0.0

def test_alternating_passes_monobit_fails_runs():
    bits = rt.to_bits(b"\xAA" * 1000)
    assert rt.monobit(bits)["p"] > 0.99 and rt.runs(bits)["p"] < 1e-10
