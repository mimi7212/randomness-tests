"""Statistical randomness tests, implemented from the formulas (scipy used only for
chi-square / normal tail probabilities). Every test returns a dict with a p-value."""
import numpy as np
from math import erfc, sqrt
from scipy.stats import chi2, norm


def to_bits(data: bytes) -> np.ndarray:
    return np.unpackbits(np.frombuffer(data, dtype=np.uint8))


def chi_square_bytes(data: bytes) -> dict:
    """H0: every byte value 0..255 is equally likely. df = 255."""
    n = len(data)
    counts = np.bincount(np.frombuffer(data, dtype=np.uint8), minlength=256)
    e = n / 256
    stat = float(((counts - e) ** 2 / e).sum())
    return {"test": "chi2_bytes", "stat": stat, "df": 255, "p": float(chi2.sf(stat, 255))}


def monobit(bits: np.ndarray) -> dict:
    """Frequency test: S = (#1 - #0); z = |S|/sqrt(n); p = erfc(z/sqrt2)."""
    n = len(bits)
    s = int(bits.sum()) * 2 - n
    z = abs(s) / sqrt(n)
    return {"test": "monobit", "stat": z, "p": erfc(z / sqrt(2))}


def runs(bits: np.ndarray) -> dict:
    """Wald-Wolfowitz runs test on a bit string (NIST SP 800-22 form).
    V = number of runs; compare with 2*n*pi*(1-pi). The p-value is computed from the
    formula even when the frequency prerequisite |pi-1/2| < 2/sqrt(n) fails."""
    n = len(bits)
    pi = bits.mean()
    v = 1 + int(np.count_nonzero(bits[1:] != bits[:-1]))
    num = abs(v - 2 * n * pi * (1 - pi))
    den = 2 * sqrt(2 * n) * pi * (1 - pi)
    p = erfc(num / den) if den > 0 else 0.0
    return {"test": "runs", "stat": v, "p": p, "prereq_ok": bool(abs(pi - 0.5) < 2 / sqrt(n))}


def serial_pairs(data: bytes) -> dict:
    """Serial test: chi-square on non-overlapping byte pairs (65536 cells, df 65535).
    Needs ~>=1M bytes so the expected count per cell is >= ~5 (here 7.6)."""
    a = np.frombuffer(data, dtype=np.uint8)
    m = len(a) // 2
    pair = a[: 2 * m : 2].astype(np.int64) * 256 + a[1 : 2 * m : 2]
    counts = np.bincount(pair, minlength=65536)
    e = m / 65536
    stat = float(((counts - e) ** 2 / e).sum())
    return {"test": "serial_pairs", "stat": stat, "df": 65535, "p": float(chi2.sf(stat, 65535)),
            "min_expected": e}


def serial_corr(data: bytes) -> dict:
    """Lag-1 serial correlation r1; under H0, r1*sqrt(n) ~ N(0,1) approximately."""
    x = np.frombuffer(data, dtype=np.uint8).astype(np.float64)
    if x.std() == 0:   # constant data: correlation undefined -> treat as definite failure
        return {"test": "serial_corr", "stat": float("nan"), "p": 0.0}
    r = float(np.corrcoef(x[:-1], x[1:])[0, 1])
    z = r * sqrt(len(x))
    return {"test": "serial_corr", "stat": r, "p": float(2 * norm.sf(abs(z)))}


TESTS = ["chi2_bytes", "monobit", "runs", "serial_pairs", "serial_corr"]


def battery(data: bytes) -> dict:
    """Run all five tests; returns {test_name: p_value}."""
    bits = to_bits(data)
    res = [chi_square_bytes(data), monobit(bits), runs(bits), serial_pairs(data), serial_corr(data)]
    return {r["test"]: r["p"] for r in res}
