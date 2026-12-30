"""Generators under test: good, weak, and deliberately broken."""
import os, random
import numpy as np


def python_mt(n, seed=1):            # Mersenne Twister (NOT cryptographic)
    return random.Random(seed).randbytes(n)

def urandom(n, seed=None):           # OS CSPRNG
    return os.urandom(n)

def _lcg_stream(n, a, c, m, shift, seed=1):
    out = np.empty(n, dtype=np.uint8); x = seed
    for i in range(n):
        x = (a * x + c) % m
        out[i] = (x >> shift) & 0xFF
    return out.tobytes()

# ANSI-C style LCG: x' = 1103515245 x + 12345 mod 2^31
def lcg_low(n, seed=1):  return _lcg_stream(n, 1103515245, 12345, 2**31, 0, seed)    # low byte: period 256!
def lcg_high(n, seed=1): return _lcg_stream(n, 1103515245, 12345, 2**31, 23, seed)   # bits 23..30: better

# Known-bad synthetic data
def biased_bits(n, seed=1, p1=0.52):
    r = np.random.default_rng(seed)
    return np.packbits(r.random(n * 8) < p1).tobytes()

def sticky_bits(n, seed=1, stay=0.55):   # Markov bits: 1/2 marginal, but P(same as previous)=stay
    r = np.random.default_rng(seed)
    flips = r.random(n * 8) >= stay
    b = (np.cumsum(flips) + int(r.integers(2))) % 2
    return np.packbits(b.astype(np.uint8)).tobytes()

def alternating(n, seed=1):  return b"\xAA" * n                    # 10101010...
def counter(n, seed=1):      return bytes(i % 256 for i in range(n))  # 0,1,...,255,0,1,...

GENERATORS = {
    "os.urandom": urandom, "Python random (MT19937)": python_mt,
    "LCG low byte": lcg_low, "LCG bits 23-30": lcg_high,
    "Biased bits (P(1)=0.52)": biased_bits, "Sticky Markov bits (stay=0.55)": sticky_bits,
    "Alternating 0xAA": alternating, "Counter 0..255": counter,
}
