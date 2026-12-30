# Is This Random? Chi-Square, Runs, and Serial Tests on Good, Weak, and Broken Generators

**Probability and Statistics Course Project — Full Technical Report**  
**Project Partners:** Syeda Maryam (`mimi7212`) & Umme Ruman  
**Date:** December 30, 2026  
**Repository Artifacts:** `randtests.py`, `generators.py`, `run_experiments.py`, `tests/test_randtests.py`, `analysis.ipynb`, `results/results.json`, `dashboard/index.html`

> **Executive Summary.** Pseudo-randomness underlies Monte Carlo simulation, randomized algorithms, statistical sampling, and cryptography—yet "looking random" is notoriously deceptive. We implemented five classical hypothesis tests from their mathematical formulas (byte chi-square, monobit frequency, Wald–Wolfowitz runs, non-overlapping byte-pair serial, and lag-1 serial correlation), validated them against published **NIST SP 800-22 Rev. 1a** worked examples and `scipy.stats.chisquare`, calibrated their Type I error rates across **500 independent 1 MB draws** of `os.urandom` (all 95% Wilson CIs contain 0.05; all Kolmogorov–Smirnov uniformity tests pass with $p \in [0.272, 0.911]$), and evaluated eight byte generators spanning cryptographically secure randomness, Mersenne Twister, a weak ANSI-C-style linear congruential generator (LCG), and deliberately flawed synthetic streams ($n = 10^6$ bytes per sample). Using Bonferroni correction ($\alpha = 0.05/5 = 0.01$) alongside an upper-tail "suspicious regularity" flag ($p > 0.99$), we demonstrate three critical statistical lessons: (1) a catastrophically weak LCG low byte achieves $p = 1.000$ on chi-square and $p > 0.994$ on monobit and runs yet fails serial pairs decisively ($p = 0$); (2) every single test has structural blind spots—pure bias is invisible to the conditional runs statistic while weak bit-level Markov stickiness escapes byte-level lag-1 correlation; and (3) statistical power matches exact normal theory across $\delta \in [0, 0.005]$, with the focused monobit test detecting bias roughly **3× smaller** than the 255-df byte chi-square test.

---

## 1. Problem Statement and Motivation

### 1.1 Why Statistical Randomness Testing Matters
Random number generators (RNGs) sit beneath nearly every quantitative discipline: bootstrap confidence intervals, Markov chain Monte Carlo (MCMC), A/B traffic splitting, randomized hashing, and cryptographic key generation. When an RNG quietly fails—because of poor bit extraction, short periods, bias, or serial dependence—downstream analyses produce silently biased estimates or completely broken security guarantees.

However, randomness is **not** a property of a single finite sequence in isolation; rather, it is a property of the *data-generating process*. Hypothesis testing therefore asks a narrower, rigorously answerable question:

> **Research Question:** Given a finite byte stream of length $n = 10^6$ bytes ($8 \times 10^6$ bits), can a compact, calibrated battery of five classical statistical tests distinguish cryptographically strong randomness (`os.urandom`) and modern general-purpose PRNGs (`MT19937`) from weak historical generators (LCG low byte) and deliberately corrupted streams—and what are the exact mathematical blind spots and power limits of each test?

### 1.2 Formal Hypotheses
For each generator under evaluation, let $X_1, X_2, \dots, X_n \in \{0, 1, \dots, 255\}$ denote its output byte sequence and $b_1, b_2, \dots, b_{8n} \in \{0, 1\}$ denote the corresponding MSB-first unpacked bit sequence. We test the composite null hypothesis:

$$H_0: X_1, \dots, X_n \stackrel{\text{i.i.d.}}{\sim} \text{Uniform}\{0, 1, \dots, 255\}$$

Equivalently, at the bit level, $b_1, \dots, b_{8n} \stackrel{\text{i.i.d.}}{\sim} \text{Bernoulli}(1/2)$. The alternative hypothesis $H_1$ is that $H_0$ is violated in at least one measurable respect: non-uniform byte frequencies, global bit imbalance, abnormal clustering or oscillation of bits, non-uniform adjacent byte pairs, or linear lag-1 autocorrelation.

### 1.3 Multiple Testing and Two-Sided Interpretation of p-Values
Applying $m = 5$ tests to the same generator inflates the family-wise false-positive rate (FWER). If the tests were independent under $H_0$, the probability of observing at least one raw $p < 0.05$ purely by chance would be:

$$P(\text{at least one } p_i < 0.05 \mid H_0) = 1 - (1 - 0.05)^5 = 1 - 0.95^5 = 0.2262 \approx 22.6\%$$

To control the FWER at $\alpha_{\text{FWER}} \le 0.05$ without assuming independence among the five test statistics, we apply the **Bonferroni correction**:

$$\alpha_{\text{Bonf}} = \frac{0.05}{5} = 0.01$$

A generator receives a **FAIL** verdict if *any* test yields $p < 0.01$. Additionally, because $p \sim \text{Uniform}(0,1)$ under $H_0$, the probability of observing at least one $p > 0.99$ under independence is only $1 - 0.99^5 \approx 4.9\%$. Extremely large p-values ($p > 0.99$) indicate outputs that agree *too closely* with theoretical expectation—a classic signature of periodic deterministic sequences such as counters or full-period low-order LCG bytes. We therefore explicitly flag $p > 0.99$ as **"suspiciously regular"** rather than treating it as strong evidence of randomness.

---

## 2. Data Sources and Generator Design

All datasets in this study are generated programmatically by [`generators.py`](generators.py) with no external downloads required, ensuring full transparency and exact reproducibility (total experiment data volume across E1–E4 is roughly 508 MB generated in memory, with deterministic seeds where applicable).

| Generator Name | Implementation | Category | Deterministic / Seed | Expected Failure Mode |
|---|---|---|---|---|
| `os.urandom` | OS CSPRNG | Baseline (Strong) | Non-deterministic (OS entropy) | None (reference true-null source) |
| `Python random (MT19937)` | `random.Random(1).randbytes(n)` | Modern PRNG | `seed=1` | None expected in basic tests (but **not** CSPRNG) |
| `LCG low byte` | $x' = (1103515245x + 12345) \bmod 2^{31}$, `(x >> 0) & 0xFF` | Weak PRNG | `seed=1` | Period **256** bijection; deterministic transitions |
| `LCG bits 23-30` | Same LCG, `(x >> 23) & 0xFF` | Improved Weak PRNG | `seed=1` | Passes basic tests; still predictable / lattice-flawed |
| `Biased bits (P(1)=0.52)` | i.i.d. $\text{Bernoulli}(0.52)$ packed into bytes | Synthetic Fault | `seed=1` (PCG64) | Marginal bit & byte imbalance; zero autocorrelation |
| `Sticky Markov bits (stay=0.55)` | 2-state symmetric Markov chain, $P(b_t = b_{t-1}) = 0.55$ | Synthetic Fault | `seed=1` (PCG64) | Balanced marginal ($0.5$) but excess clustering |
| `Alternating 0xAA` | Constant byte `10101010` (`0xAA`) repeated | Degenerate Fault | Deterministic | Zero variance; maximal bit alternation |
| `Counter 0..255` | Periodic `i mod 256` byte sequence | Degenerate Fault | Deterministic | Uniform marginals; deterministic $X_{t+1} = (X_t + 1) \bmod 256$ |

### 2.1 Why the ANSI-C-Style LCG Low Byte Has Period 256
Consider the linear congruential recurrence $x_{t+1} = (a x_t + c) \bmod 2^{31}$ with $a = 1103515245$ and $c = 12345$. Because the modulus is a power of two ($2^{31}$), arithmetic modulo $2^8 = 256$ completely decouples from higher bits:

$$x_{t+1} \bmod 256 = (a \bmod 256)(x_t \bmod 256) + (c \bmod 256) \pmod{256}$$

Evaluating the constants modulo 256 gives:
- $a \bmod 256 = 1103515245 \bmod 256 = 109$, so $a - 1 = 108 \equiv 0 \pmod{4}$.
- $c \bmod 256 = 12345 \bmod 256 = 57$, which is odd ($\gcd(57, 256) = 1$).

By the **Hull–Dobell theorem**, a power-of-two LCG achieves full period $m$ if and only if $c$ is odd and $a - 1$ is divisible by $4$. Both conditions hold for $m = 256$, proving that the low byte forms a deterministic bijection cycling through *every* value $0, 1, \dots, 255$ exactly once every 256 steps. (Note: historic ANSI C documentation actually recommended returning `(x >> 16) & 0x7FFF` specifically to avoid these short-period low bits; here `shift=0` isolates the classic mistake and `shift=23` illustrates extracting the top 8 bits.)

---

## 3. Statistical Methodology

All five test statistics are implemented directly from their mathematical definitions in [`randtests.py`](randtests.py), relying on `scipy.stats` solely for upper-tail probabilities (`chi2.sf`, `norm.sf`) and `math.erfc` for normal error functions.

| Test | Input Level | Statistic Formula | Null Distribution | What It Detects | Primary Blind Spot |
|---|---|---|---|---|---|
| **Chi-square bytes** (`chi2_bytes`) | Bytes ($n$) | $\chi^2 = \sum_{k=0}^{255} \frac{(O_k - E)^2}{E}$, $E = n/256$ | $\chi^2_{255}$ | Non-uniform byte histogram | Order / dependence (ignores permutations) |
| **Monobit** (`monobit`) | Bits ($N=8n$) | $S = \sum(2b_i - 1)$, $z = \frac{|S|}{\sqrt{N}}$ | $p = \text{erfc}(z/\sqrt{2})$ | Global bias in 0s vs 1s | Alternating or Markov patterns with 50/50 split |
| **Runs** (`runs`) | Bits ($N=8n$) | $V = 1 + \sum \mathbb{I}(b_i \neq b_{i-1})$ | $p = \text{erfc}\!\left(\frac{|V - 2N\pi(1-\pi)|}{2\sqrt{2N}\pi(1-\pi)}\right)$ | Too few (sticky) or too many (alternating) flips | Pure i.i.d. bias (conditions on observed $\pi$) |
| **Serial pairs** (`serial_pairs`) | Non-overlapping pairs ($m = \lfloor n/2 \rfloor$) | $\chi^2 = \sum_{i,j=0}^{255} \frac{(O_{ij} - E)^2}{E}$, $E = m/65536$ | $\chi^2_{65535}$ | Joint byte-pair non-uniformity & 1-step dependence | Needs large $n$ ($E \ge 5 \implies n \gtrsim 655{,}360$) |
| **Lag-1 correlation** (`serial_corr`) | Bytes ($n$) | $r_1 = \text{Corr}(X_{1:n-1}, X_{2:n})$, $z = r_1\sqrt{n}$ | $p = 2\,\Phi(-|z|)$ | Linear correlation between consecutive bytes | Non-linear dependence; bit-level coupling dilution |

### 3.1 Implementation Details and Edge-Case Handling
1. **Expected-count validity for `serial_pairs`.** At $n = 1{,}000{,}000$ bytes, there are $m = 500{,}000$ non-overlapping byte pairs across $256^2 = 65{,}536$ cells, giving $E = 500{,}000 / 65{,}536 = 7.6294$ per cell. This safely satisfies Cochran's classical guideline ($E \ge 5$) for the chi-square asymptotic approximation. Non-overlapping pairs are used intentionally so pair counts form a single multinomial vector without autocorrelation between adjacent cells.
2. **Zero-variance handling in `serial_corr`.** For a constant byte stream such as `Alternating 0xAA` (every byte equals `170`), sample standard deviation is zero and Pearson correlation is undefined (`NaN`). Our implementation explicitly returns `stat = NaN, p = 0.0` so constant streams register as definite failures rather than propagating `NaN` silently.
3. **NIST SP 800-22 runs prerequisite.** NIST SP 800-22 §2.3.4 specifies a pre-check requiring $|\pi - 1/2| < \tau = 2/\sqrt{N}$ before executing the runs test; failing this prerequisite implies the monobit test already fails and the runs test is formally skipped (reported as `p = 0`). Our `runs()` implementation records the boolean flag `prereq_ok`, **but intentionally still evaluates the Wald–Wolfowitz formula** so we can empirically observe the conditional blind spot on biased sequences. We highlight this crucial distinction in Section 5.4 and in our AI-Use Log.

### 3.2 Experimental Protocol
Four experiments are orchestrated by [`run_experiments.py`](run_experiments.py) and archived in [`results/results.json`](results/results.json):
- **E1 (Main Battery):** Run all 5 tests on $n = 10^6$ bytes from each of the 8 generators.
- **E2 (Type I Error Calibration):** Run all 5 tests on $R = 500$ independent 1 MB draws of `os.urandom`. Compute empirical rejection rates at $\alpha = 0.05$, 95% Wilson score confidence intervals, and two-sided Kolmogorov–Smirnov (KS) p-values testing $p \sim \text{Uniform}(0,1)$.
- **E3 (Power vs. Bias):** For bit biases $\delta \in \{0, 0.0005, 0.001, 0.0015, 0.002, 0.003, 0.005\}$ with $P(1) = 0.5 + \delta$ and $N = 10^6$ bits, simulate $R = 300$ replications (NumPy PCG64, seed `42`) and compare empirical rejection rates at $\alpha = 0.05$ for `monobit`, `chi2_bytes`, and `runs` against the closed-form normal approximation.
- **E4 (Sample-Size Scaling):** Evaluate `LCG low byte` at $n \in \{10^3, 10^4, 10^5, 10^6\}$ bytes using `chi2_bytes`, `runs`, and `serial_corr` (excluding `serial_pairs` at small $n$ where $E \ll 5$: $E = 0.0076$ at $10^3$, $0.0763$ at $10^4$, $0.7629$ at $10^5$).

---

## 4. Validation and Type I Error Calibration

Before interpreting results on unknown or weak generators, we verify that the tests themselves are mathematically correct and properly calibrated.

### 4.1 Unit Tests Against NIST SP 800-22 Rev. 1a and `scipy`
The test suite [`tests/test_randtests.py`](tests/test_randtests.py) contains five assertions (all passing):
1. **NIST Monobit worked example (§2.1.8):** Bitstring `1011010101` ($n=10$, $S_{10}=2$, $s_{\text{obs}} = 2/\sqrt{10} = 0.632455532$) yields $p = 0.527089$ (verified directly against published NIST SP 800-22 Rev. 1a; matches within $10^{-5}$).
2. **NIST Runs worked example (§2.3.8):** Bitstring `1001101011` ($n=10$, $\pi=0.6$, $\tau=0.632456$, $V_{10}=7$) yields $p = 0.147232$ (verified directly against published NIST SP 800-22 Rev. 1a; matches within $10^{-5}$).
3. **Chi-square cross-check:** On 100,000 uniform random bytes, `chi_square_bytes` matches `scipy.stats.chisquare` to relative error $< 10^{-9}$.
4. **Exact zero statistic:** `bytes(range(256)) * 100` (exact multiple of 256) yields $\chi^2 = 0.0$ exactly.
5. **Known directional contrast:** `b"\xAA" * 1000` passes monobit ($p > 0.99$) while catastrophically failing runs ($p < 10^{-10}$).

### 4.2 Empirical Type I Error Calibration (E2)
With $R = 500$ independent 1 MB `os.urandom` draws, a well-calibrated test evaluated at $\alpha = 0.05$ should reject approximately $25$ times (standard error $\sqrt{0.05 \times 0.95 / 500} = 0.0097$) and produce p-values uniformly distributed over $[0,1]$.

| Test | Rejection Rate at $\alpha = 0.05$ | 95% Wilson CI | KS Uniformity p-Value | Calibrated? |
|---|---|---|---|---|
| `chi2_bytes` | 0.052 (26/500) | [0.036, 0.075] | 0.901 | Yes |
| `monobit` | 0.050 (25/500) | [0.034, 0.073] | 0.911 | Yes |
| `runs` | 0.052 (26/500) | [0.036, 0.075] | 0.377 | Yes |
| `serial_pairs` | 0.048 (24/500) | [0.032, 0.070] | 0.272 | Yes |
| `serial_corr` | 0.056 (28/500) | [0.039, 0.080] | 0.634 | Yes |

Every 95% Wilson CI comfortably spans `0.05`, and no KS test approaches rejection (minimum $p = 0.272$). Visually, the five 10-bin histograms in Figure 1 fluctuate flatly around the expected 50 counts per bin, confirming that the asymptotic $\chi^2$ and normal approximations are well behaved at $n = 10^6$ bytes.

![Calibration p-value histograms for 500 samples of 1 MB os.urandom](results/fig_pvalue_hist.png)
*Figure 1: Empirical p-value distributions across 500 independent 1 MB draws of `os.urandom`. Under a valid null implementation, every histogram approximates $\text{Uniform}(0,1)$ (~50 draws per bin).*

---

## 5. Empirical Results and Deep Diagnostics

### 5.1 Main Battery Results (E1, $n = 10^6$ Bytes)
Table 2 reports raw p-values from [`results/results.json`](results/results.json). Bold values indicate rejection under Bonferroni ($\alpha = 0.01$); daggers ($\dagger$) mark suspiciously regular upper-tail values ($p > 0.99$).

| Generator | `chi2_bytes` | `monobit` | `runs` | `serial_pairs` | `serial_corr` | Verdict ($\alpha = 0.01$) |
|---|---|---|---|---|---|---|
| `os.urandom` | 0.045 | 0.340 | 0.881 | 0.573 | 0.922 | PASS |
| `Python random (MT19937)` | 0.630 | 0.265 | 0.016 | 0.110 | 0.643 | PASS |
| `LCG low byte` | **1.000**$\dagger$ | 0.997$\dagger$ | 0.995$\dagger$ | **0** | **5.36e-66** | **FAIL** (serial, corr) |
| `LCG bits 23-30` | 0.670 | 0.140 | 0.755 | 0.891 | 0.206 | PASS |
| `Biased bits (P(1)=0.52)` | **0** | **0** | 0.971\* | **1.47e-258** | 0.382 | **FAIL** (chi2, monobit, serial) |
| `Sticky Markov bits (stay=0.55)` | **0** | 0.035 | **0** | **0** | 0.139 | **FAIL** (chi2, runs, serial) |
| `Alternating 0xAA` | **0** | 1.000$\dagger$ | **0** | **0** | **0** (NaN→0) | **FAIL** (chi2, runs, serial, corr) |
| `Counter 0..255` | **1.000**$\dagger$ | 0.964 | 0.982 | **0** | **0** | **FAIL** (serial, corr) |

*\*Note: For `Biased bits`, the NIST runs prerequisite $|\pi - 0.5| < 2/\sqrt{8\times 10^6} = 0.000707$ is violated by **28.3×**. The value `0.971` reflects the raw conditional Wald–Wolfowitz statistic when the prerequisite is bypassed.*

### 5.2 Explaining the Benign Low p-Values
Both `os.urandom` (`chi2_bytes` $p = 0.045$) and `MT19937` (`runs` $p = 0.016$) display one raw p-value below `0.05`. Neither constitutes evidence against $H_0$: both stay above $\alpha_{\text{Bonf}} = 0.01$, and as shown in Section 1.3, seeing at least one $p < 0.05$ across five tests occurs **22.6%** of the time purely by chance.

### 5.3 Subtle Remainder Arithmetic at $n = 10^6$ Bytes
An earlier summary draft stated that `LCG low byte` and `Counter 0..255` achieve "exact equality" across all 256 byte values. In reality, $1{,}000{,}000$ is **not** divisible by $256$:

$$1{,}000{,}000 = 3{,}906 \times 256 + 64 \quad (E = 3{,}906.25)$$

Because both `Counter 0..255` and the full-period `LCG low byte` bijection visit every byte value $3{,}906$ times plus a tail of 64 distinct bytes (visiting those 64 values $3{,}907$ times), the exact chi-square statistic is:

$$\chi^2 = \frac{64(0.75)^2 + 192(-0.25)^2}{3{,}906.25} = \frac{48}{3{,}906.25} = 0.012288$$

With $\text{df} = 255$, $\chi^2 = 0.012288$ rounds to `p = 1.000` in IEEE-754 double precision, explaining the upper-tail warning. For `Counter 0..255`, this exact 64-byte remainder (`0..63`) also explains why `monobit` equals `0.963904` instead of `1.000`: bytes `0..63` always have their two MSBs equal to `0`, containing only $64 \times 3 = 192$ ones rather than the expected $256$. Thus $S = 2(192 - 256) = -128$, $z = 128/\sqrt{8\times 10^6} = 0.045255$, and $\text{erfc}(z/\sqrt{2}) = 0.963904$—matching `results.json` to six decimal places.

### 5.4 Diagnosing Every Blind Spot
1. **Why `Biased bits (P(1)=0.52)` passes `serial_corr` ($p = 0.382$) and raw `runs` ($p = 0.971$).** The bits are strictly i.i.d.—biased, not dependent—so consecutive bytes have zero true linear covariance ($r_1 = 0$ asymptotically). Meanwhile `serial_pairs` rejects overwhelmingly ($p = 1.47\times 10^{-258}$) because it tests *joint uniformity* over all $65{,}536$ pairs, which fails whenever marginal byte probabilities are skewed. The conditional `runs` formula centers $V$ at $2N\pi(1-\pi)$, factoring out the observed bias $\pi$; under NIST rules, however, its prerequisite check catches the 28.3× violation first.
2. **Why `Sticky Markov bits (stay=0.55)` escapes `serial_corr` ($p = 0.139$).** At the bit level, consecutive bits share lag-1 correlation $\rho = 2(0.55) - 1 = 0.10$, so lag-$\ell$ correlation is $0.10^\ell$—easily crushing `runs` ($p = 0$). However, packing 8 consecutive bits MSB-first into a byte heavily dilutes inter-byte correlation: the strongest coupling connects the **LSB** of byte $t$ (weight $2^0 = 1$) to the **MSB** of byte $t+1$ (weight $2^7 = 128$). Summing over all $8 \times 8$ bit pairs gives:
   - $\text{Cov}(X_t, X_{t+1}) = \sum_{j=0}^7 \sum_{k=0}^7 2^{7-j} 2^{7-k} (0.25)(0.10)^{k + 8 - j} = 4.2105$
   - $\text{Var}(X_t) = \sum_{j=0}^7 \sum_{k=0}^7 2^{7-j} 2^{7-k} (0.25)(0.10)^{|k - j|} = 6{,}036.0855$
   - Theoretical byte correlation: $r_1 = 4.2105 / 6{,}036.0855 = 0.000698$, yielding expected $z = r_1\sqrt{10^6} = 0.698$ (two-sided $p \approx 0.486$ under the mean!). Thus lag-1 byte correlation simply lacks statistical power against mild bit-level stickiness, whereas `runs`, `chi2_bytes` (skewed by intra-byte clustering toward `0x00` and `0xFF`), and `serial_pairs` all reject with $p = 0$.
3. **Why `LCG bits 23-30` passes—without being "good".** Shifting right by 23 bits discards the short-period lower bits, eliminating the period-256 bijection in our sample. Passing all five tests at $n = 10^6$ bytes means only that *we failed to reject $H_0$*; the underlying 31-bit LCG remains completely predictable after observing two consecutive outputs and exhibits known hyperplane lattice structure detectable by spectral or Marsaglia tests.

---

## 6. Statistical Power Analysis (E3) and Sample-Size Scaling (E4)

### 6.1 Closed-Form Monobit Power vs. Simulation
Consider i.i.d. bits with $P(1) = 0.5 + \delta$ and sequence length $N = 10^6$ bits. Let $K \sim \text{Binomial}(N, 0.5 + \delta)$, so $S = 2K - N$ has mean $2N\delta$ and variance $4N(0.25 - \delta^2) \approx N$ for small $\delta$. Under a two-sided normal test at $\alpha = 0.05$ ($z_{0.975} \approx 1.96$), the theoretical power is:

$$\text{Power}(\delta) = \Phi\!\left(2\sqrt{N}\,\delta - 1.96\right) + \Phi\!\left(-2\sqrt{N}\,\delta - 1.96\right)$$

Table 3 compares exact theory against $R = 300$ simulated draws per bias level (maximum simulation SE $= \sqrt{0.25/300} \approx 0.029$). Note that using `1.96` rather than exact $z_{0.975} = 1.959964$ yields `0.049996` at $\delta = 0$.

| Bias $\delta$ | `monobit` (Simulated) | `monobit` (Theory) | `chi2_bytes` (Simulated) | `runs` (Simulated) |
|---|---|---|---|---|
| 0.0000 | 0.067 | 0.050 | 0.057 | 0.053 |
| 0.0005 | 0.173 | 0.170 | 0.057 | 0.050 |
| 0.0010 | 0.530 | 0.516 | 0.073 | 0.080 |
| 0.0015 | 0.873 | 0.851 | 0.090 | 0.063 |
| 0.0020 | 0.970 | 0.979 | 0.163 | 0.063 |
| 0.0030 | 1.000 | 1.000 | 0.467 | 0.043 |
| 0.0050 | 1.000 | 1.000 | 0.987 | 0.043 |

![Statistical power curve vs bit bias delta](results/fig_power.png)
*Figure 2: Power at $\alpha = 0.05$ ($N = 10^6$ bits) as a function of bit bias $\delta$. Monobit simulation (blue) tracks the closed-form normal curve (dashed black) within Monte Carlo error. Byte chi-square (orange) requires roughly 3× larger bias for equivalent power, while raw runs (green) remains flat at $\approx 0.05$.*

The empirical curves reveal a textbook degrees-of-freedom penalty: to achieve ~80–85% power, `monobit` (1 df) requires only $\delta \approx 0.0014$, whereas `chi2_bytes` (255 df) requires $\delta \approx 0.0040$—nearly **3× larger bias**—because it dilutes the single directional signal of bit bias across 255 orthogonal byte-count dimensions. Meanwhile, the conditional `runs` statistic hovers near the nominal Type I rate of `0.05` across the entire sweep, empirically confirming its invariance to pure i.i.d. bias.

### 6.2 Sample-Size Scaling on LCG Low Byte (E4)
How quickly do different tests expose `LCG low byte` as sample size grows?

| Sample Size $n$ (Bytes) | `chi2_bytes` p-Value | `runs` p-Value | `serial_corr` p-Value | `serial_pairs` Expected $E$ |
|---|---|---|---|---|
| 1,000 | 1.000$\dagger$ | 0.806 | 0.629 | 0.0076 *(omitted)* |
| 10,000 | 1.000$\dagger$ | 0.972 | 0.089 | 0.0763 *(omitted)* |
| 100,000 | 1.000$\dagger$ | 0.977 | **5.84e-8** | 0.7629 *(omitted)* |
| 1,000,000 | 1.000$\dagger$ | 0.995$\dagger$ | **5.36e-66** | 7.6294 *(decisive: $p=0$)* |

At $n = 1{,}000$ and $10{,}000$ bytes, **none** of the three small-sample-safe tests rejects at $\alpha = 0.01$. Even though the sequence repeats identically every 256 bytes, `serial_corr` crosses significance only between $10^4$ and $10^5$ bytes ($p = 5.84 \times 10^{-8}$ at $10^5$). Meanwhile, `chi2_bytes` stays locked at `1.000` regardless of sample size, illustrating that **more data cannot rescue a test that is blind to the defect**.

---

## 7. Key Takeaways

1. **Passing marginal tests does not prove randomness.** `LCG low byte` yields `p = 1.000` on chi-square and `> 0.994` on monobit and runs yet fails serial dependence catastrophically.
2. **Upper-tail p-values ($p > 0.99$) are diagnostic red flags.** Under $H_0$, matching expectations *too perfectly* is just as suspicious as deviating wildly.
3. **No single test is sufficient—batteries must cover distinct failure modes.** Global bias, bit-level clustering, joint pair structure, and linear correlation each expose different defects; byte packing can even mask strong bit-level Markov dependence from byte-level autocorrelation.
4. **Focused tests dominate omnibus tests in power.** When testing a specific hypothesis (1 df monobit vs. 255 df byte chi-square), the targeted test detects roughly 3× smaller bias at the same sample size.
5. **Statistical tests cannot certify cryptographic security.** `Python random (MT19937)` passes every test effortlessly, yet observing 624 consecutive 32-bit outputs completely recovers its internal state. Statistical testing can only *fail to reject* $H_0$; security requires cryptographic proofs and assumptions.

---

## 8. Limitations and Threats to Validity

- **Single realization in E1:** Table 2 tests one $10^6$-byte sample per generator. While E2 quantifies null p-value variability, replicating E1 across 50–100 seeds per generator would yield rejection-rate intervals rather than point p-values.
- **Asymptotic validity of `serial_pairs`:** With 65,536 cells, the chi-square approximation breaks down well below $n \approx 6.5 \times 10^5$ bytes (as documented in Table 4). Overlapping-pair variants or G-tests/exact permutation checks would be required for small samples.
- **Limited test coverage:** Our five-test battery does not probe higher-dimensional lattice structure (e.g., Marsaglia's spectral test against RANDU), linear complexity (Berlekamp–Massey), discrete Fourier periodicity, or approximate entropy. Production audits should use **NIST SP 800-22**, **TestU01 (BigCrush)**, or **PractRand**.
- **Power study replication noise:** With $R = 300$ replications in E3, simulation SE reaches $\approx 0.029$ near power $0.5$. Running $R = 2{,}000$ would narrow confidence bands to $\approx 0.01$.
- **Historical LCG note:** The constant tuple $(1103515245, 12345, 2^{31})$ is illustrative of ANSI-C-style LCGs rather than a claim about any modern library's default PRNG.
- **Logging provenance:** In the original run archive, `results/run_log.txt` duplicates the JSON stdout of `run_experiments.py` rather than capturing `pytest` output and runtime wall-clock logs; re-running with explicit tee/capture is recommended in future revisions.

---

## 9. Team Contributions and Task Division

This project was completed collaboratively by **Syeda Maryam** and **Umme Ruman**, dividing the statistical modeling, empirical experiments, verification checks, and deliverables across both partners:

| Project Partner | Assigned Analysis & Deliverable Responsibilities |
|---|---|
| **Syeda Maryam** | Problem formulation & Bonferroni multiple-testing design; core implementation of `randtests.py` (`chi2_bytes`, `monobit`, `serial_pairs`) and `generators.py`; Type I error calibration (**E2**, 500 × 1 MB `os.urandom`, Wilson CIs & KS checks); interactive web dashboard (`dashboard/index.html`), 3-minute demo tour & script (`DEMO_SCRIPT.md`); GitHub repository publishing & LinkedIn visual card. |
| **Umme Ruman** | Implementation & edge-case review of `runs()` (NIST §2.3.4 prerequisite flag) and `serial_corr()` (zero-variance handling); NIST SP 800-22 Rev. 1a primary-source verification (§2.1.8 & §2.3.8); statistical power analysis (**E3**, simulated vs. closed-form normal curve) & LCG low-byte sample-size scaling (**E4**); deep blind-spot diagnostics (Hull–Dobell period-256 analysis, $10^6 \bmod 256 = 64$ remainder check, Sticky Markov MSB-first covariance dilution); joint review of `REPORT.md`, `analysis.ipynb`, and `AI_USE_LOG.md`. |
| **Joint Work** | Main 8-generator × 5-test experimental evaluation (**E1**), interpretation of upper-tail regularity flags ($p > 0.99$), limitations analysis, independent numerical cross-checking of AI outputs, and final quality review of all deliverables. |

---

## 10. Reproducibility

```bash
git clone https://github.com/mimi7212/randomness-tests.git
cd randomness-tests
pip install -r requirements.txt
python -m pytest -q tests     # Validates NIST SP 800-22 examples and scipy match
python run_experiments.py      # ~20 s; regenerates results/results.json and both figures
jupyter notebook analysis.ipynb
```

An interactive zero-dependency web dashboard is also included at [`dashboard/index.html`](dashboard/index.html), allowing instant inspection of all results, interactive power-curve exploration, and live in-browser testing of custom or generated byte streams.

---

## 11. References

1. Rukhin, A., et al. (2010). *A Statistical Test Suite for Random and Pseudorandom Number Generators for Cryptographic Applications.* **NIST Special Publication 800-22, Revision 1a.** (§2.1 Frequency/Monobit Test; §2.3 Runs Test.)
2. Knuth, D. E. (1997). *The Art of Computer Programming, Volume 2: Seminumerical Algorithms* (3rd ed.). Addison-Wesley. (Hull–Dobell theorem & LCG spectral structure.)
3. L'Ecuyer, P., & Simard, R. (2007). TestU01: A C library for empirical testing of random number generators. *ACM Transactions on Mathematical Software*, 33(4).
4. Wilson, E. B. (1927). Probable inference, the law of succession, and statistical inference. *Journal of the American Statistical Association*, 22(158), 209–212.
5. Matsumoto, M., & Nishimura, T. (1998). Mersenne Twister: A 623-dimensionally equidistributed uniform pseudo-random number generator. *ACM Transactions on Modeling and Computer Simulation*, 8(1), 3–30.
