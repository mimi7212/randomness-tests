# Data & Experiment Results

All datasets in this project are generated programmatically (zero external downloads required) via [`generators.py`](../generators.py) and evaluated by [`run_experiments.py`](../run_experiments.py). No static binary sample dumps are committed because `10^6` bytes × 8 generators (plus 500 × 1 MB `os.urandom` calibration draws = **508 MB**) are fully reproducible from code in ~20 seconds.

## Files

| File | Description |
|---|---|
| `results.json` | Machine-readable output for experiments `E1` (main 8×5 battery), `E2` (500-rep Type I calibration), `E3` (bias power curve vs theory), and `E4` (LCG low-byte sample-size scaling). |
| `run_log.txt` | Raw stdout snapshot printed by `run_experiments.py` (matches `results.json`). |
| `fig_pvalue_hist.png` | 5-panel histogram of `os.urandom` p-values (500 × 1 MB draws) checking uniformity under $H_0$. |
| `fig_power.png` | Statistical power curve at $\alpha = 0.05$ ($n = 10^6$ bits) comparing simulated Monobit, theoretical Monobit, Chi-square bytes, and Runs tests across bias $\delta \in [0, 0.005]$. |

## Data Sources & Reproducibility

| Source | Type | Seed / Deterministic? |
|---|---|---|
| `os.urandom` | OS CSPRNG | Non-deterministic (varies each run) |
| `Python random (MT19937)` | Mersenne Twister PRNG | `seed=1` |
| `LCG low byte` | $x' = (1103515245x + 12345) \bmod 2^{31}$, shift `0` | `seed=1` |
| `LCG bits 23-30` | Same LCG, shift `23` | `seed=1` |
| `Biased bits (P(1)=0.52)` | i.i.d. Bernoulli(0.52), NumPy PCG64 | `seed=1` |
| `Sticky Markov bits (stay=0.55)` | 2-state symmetric Markov chain, NumPy PCG64 | `seed=1` |
| `Alternating 0xAA` | Constant `10101010...` byte stream | Deterministic |
| `Counter 0..255` | Periodic `i mod 256` byte stream | Deterministic |

To regenerate everything from scratch:

```bash
pip install -r requirements.txt
python -m pytest -q tests
python run_experiments.py
```
