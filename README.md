# Is This Random? — Statistical Randomness Tests on Good, Weak, and Broken Generators

[![Tests](https://img.shields.io/badge/NIST%20SP%20800--22-Validated-22c55e)](#validation--calibration)
[![Python](https://img.shields.io/badge/Python-3.10%2B-38bdf8)](requirements.txt)
[![Live Dashboard](https://img.shields.io/badge/Live%20Dashboard-GitHub%20Pages-6366f1)](https://mimi7212.github.io/randomness-tests/dashboard/)
[![License: MIT](https://img.shields.io/badge/License-MIT-slate.svg)](LICENSE)

> **Can a weak random number generator score `p = 1.000` on a chi-square test and still be completely broken?**  
> Yes — and this project proves why.

## Abstract

This Probability & Statistics project (by **Syeda Maryam** & project partner **Umme Ruman**) implements five classical statistical randomness tests **from their mathematical formulas**—byte chi-square, monobit frequency, Wald–Wolfowitz runs, non-overlapping byte-pair serial, and lag-1 serial correlation—validates them against published **NIST SP 800-22 Rev. 1a** worked examples (`p = 0.527089`, `0.147232`) and `scipy`, calibrates Type I error rates across **500 × 1 MB draws of `os.urandom`**, and evaluates **8 byte generators** spanning OS cryptographic randomness, Mersenne Twister (`MT19937`), an ANSI-C-style LCG, and synthetic failure modes ($n = 10^6$ bytes per sample, Bonferroni `α = 0.05 / 5 = 0.01`, upper-tail regularity flag `p > 0.99`). Our results show that a period-256 LCG low byte passes chi-square (`p = 1.000`) yet fails serial dependence (`p = 0`), every individual test exhibits mathematical blind spots, and focused tests detect bias roughly **3× smaller** than 255-df byte chi-square tests.

## Why This Matters for Cybersecurity

Unpredictable randomness is a foundational pillar of modern cybersecurity:
- **Cryptographic keys, IVs, nonces & salts:** TLS/SSH keys, password salts, CSRF tokens, and session IDs collapse if generated with weak or predictable PRNGs (e.g., LCGs, biased entropy sources, or unseeded timers).
- **Real-world failure awareness:** Historic vulnerabilities (such as weak PRNG seeding in Debian OpenSSL or predictable nonces in ECDSA) show that small entropy or bias flaws can lead directly to complete key recovery and authentication bypass.
- **Statistical testing ≠ cryptographic security:** Even though Python's `MT19937` passes all five statistical tests cleanly, observing 624 outputs allows full internal state recovery. Security engineering therefore requires **cryptographically secure PRNGs (CSPRNGs)**—such as `os.urandom`, Python's `secrets`, or Web Crypto `crypto.getRandomValues()`—and treats statistical batteries (like NIST SP 800-22) as **sanity checks** that can only reject broken generators, never certify security.

---

## Interactive Dashboard Preview

Launch the **[Live Interactive Dashboard →](https://mimi7212.github.io/randomness-tests/dashboard/)** (or open [`dashboard/index.html`](dashboard/index.html) offline in any browser) to explore the results heatmap, drag power-curve sliders, run all tests live in JavaScript, or launch the built-in **3-Minute Guided Demo Tour**.

![Interactive Randomness Testing Dashboard](assets/dashboard_preview.png)

---

## Project Deliverables

| Deliverable | File | Description |
|---|---|---|
| **Code & Tests** | [`randtests.py`](randtests.py), [`generators.py`](generators.py), [`run_experiments.py`](run_experiments.py), [`tests/`](tests/) | Formula-level Python implementations + 5 passing validation tests |
| **Analysis Notebook** | [`analysis.ipynb`](analysis.ipynb) | Reproducible Jupyter walkthrough with diagnostics & figures |
| **Data & Results** | [`results/`](results/README.md) (`results.json`, PNG plots) | Programmatically generated 508 MB experiment outputs summarized |
| **Full Report (5–8 pages)** | [`REPORT.md`](REPORT.md) | Problem, data, method, calibration, results, power, limitations |
| **Interactive App + Demo Script** | [`dashboard/index.html`](dashboard/index.html), [`DEMO_SCRIPT.md`](DEMO_SCRIPT.md) | Zero-dependency live web app + 3-minute guided tour & script |
| **AI-Use Log (1–2 pages)** | [`AI_USE_LOG.md`](AI_USE_LOG.md) | Tools used, key prompts, real errors caught, verification steps |
| **Visual Card** | [`assets/linkedin_visual.png`](assets/linkedin_visual.png) | 1200 × 627 exact-data infographic card |

---

## Main Results Summary (`n = 10^6` Bytes)

| Source | `chi2_bytes` | `monobit` | `runs` | `serial_pairs` | `serial_corr` | Verdict (`α = 0.01`) |
|---|---:|---:|---:|---:|---:|---|
| `os.urandom` | 0.045 | 0.340 | 0.881 | 0.573 | 0.922 | **PASS** |
| `Python random (MT19937)` | 0.630 | 0.265 | 0.016 | 0.110 | 0.643 | **PASS** *(not CSPRNG)* |
| `LCG low byte` | **1.000**† | 0.997† | 0.995† | **0** | **5.36e-66** | **FAIL** |
| `LCG bits 23-30` | 0.670 | 0.140 | 0.755 | 0.891 | 0.206 | **PASS** *(still predictable)* |
| `Biased bits (P(1)=0.52)` | **0** | **0** | 0.971\* | **1.47e-258** | 0.382 | **FAIL** |
| `Sticky Markov bits (stay=0.55)` | **0** | 0.035 | **0** | **0** | 0.139 | **FAIL** |
| `Alternating 0xAA` | **0** | 1.000† | **0** | **0** | **0** (NaN→0) | **FAIL** |
| `Counter 0..255` | **1.000**† | 0.964 | 0.982 | **0** | **0** | **FAIL** |

*† Flagged as suspiciously regular (`p > 0.99`). \* Raw conditional runs statistic; fails NIST SP 800-22 §2.3.4 prerequisite by 28.3×.*

---

## Validation & Calibration

- **NIST SP 800-22 Rev. 1a §2.1.8 (Monobit):** `1011010101` → `p = 0.527089` (exact match)
- **NIST SP 800-22 Rev. 1a §2.3.8 (Runs):** `1001101011` → `p = 0.147232` (exact match)
- **Chi-square vs. `scipy.stats.chisquare`:** relative error `< 1e-9`
- **Type I Error Calibration (`E2`):** 500 × 1 MB `os.urandom` draws — every 95% Wilson CI spans `0.05` and every KS uniformity test passes (`p = 0.272–0.911`).

![Calibration p-value histograms](results/fig_pvalue_hist.png)

![Statistical power vs bias](results/fig_power.png)

---

## Quickstart

```bash
pip install -r requirements.txt
python -m pytest -q tests       # Validate NIST SP 800-22 examples and scipy
python run_experiments.py      # ~20 s; regenerates results/results.json & figures
jupyter notebook analysis.ipynb
```

To view the interactive dashboard locally, open `dashboard/index.html` in Chrome, Edge, or Firefox—no server or install required. To publish a live URL on GitHub Pages: **Settings → Pages → Deploy from branch (`main`, `/ (root)`)**, then open `https://<username>.github.io/<repo>/dashboard/`.

---

## LinkedIn Visual Card

![LinkedIn summary card](assets/linkedin_visual.png)

---

## Repository Structure

```text
randomness-tests/
├── randtests.py                # 5 statistical tests from first principles
├── generators.py               # 8 byte generators (CSPRNG, MT, LCG, synthetic faults)
├── run_experiments.py          # Experiments E1–E4 + matplotlib figure generation
├── analysis.ipynb              # Reproducible Jupyter notebook walkthrough
├── requirements.txt            # Python dependencies
├── tests/
│   └── test_randtests.py       # Unit tests vs NIST SP 800-22 & scipy
├── results/
│   ├── README.md               # Data generation & provenance documentation
│   ├── results.json            # Full JSON output for E1–E4
│   ├── run_log.txt             # Saved stdout snapshot
│   ├── fig_pvalue_hist.png     # E2 calibration histograms
│   └── fig_power.png           # E3 power curve vs bias
├── dashboard/
│   └── index.html              # Standalone interactive lab + 3-min demo tour
├── assets/
│   ├── dashboard_preview.png   # README dashboard screenshot
│   └── linkedin_visual.png     # 1200×627 LinkedIn infographic card
├── REPORT.md                   # Complete 5–8 page technical report
├── AI_USE_LOG.md               # 1–2 page AI-use & verification log
├── DEMO_SCRIPT.md              # 3-minute timed narration script
├── .gitignore
└── LICENSE                     # MIT
```

## Team & License

- **Syeda Maryam (`mimi7212`)** — test framework, E2 calibration, interactive dashboard, demo tour, GitHub publishing & LinkedIn visual.
- **Umme Ruman** *(Project Partner)* — runs/correlation edge-case review, NIST SP 800-22 verification, E3 power analysis, E4 LCG scaling & blind-spot diagnostics.

Released under the [MIT License](LICENSE).
