# AI-Use Log — *Is This Random?* Project

**Length:** ~1.5 pages  
**Course Project:** Probability and Statistics — Chi-Square, Runs, and Serial Tests  
**Project Partners:** Syeda Maryam (`mimi7212`) & Umme Ruman  
**Date:** December 30, 2026

> **Accountability Statement:** AI assistants were used for scaffolding code, drafting documentation, expanding the report, building the interactive dashboard, and automating verification checks. Every mathematical formula, external citation, numerical claim, and statistical interpretation was independently checked before final submission.

---

## 1. AI Tools Used

| Stage | Tool / Model | Purpose |
|---|---|---|
| Initial prototype & experiment bundle | General AI coding assistant *(prior session)* | Drafted `randtests.py`, `generators.py`, `run_experiments.py`, `tests/test_randtests.py`, initial figures, and 2-page draft report. |
| Audit, verification & final deliverables | Google Antigravity (Gemini) | Audited code and statistics, verified NIST SP 800-22 Rev. 1a values via web search, independently recomputed formulas in PowerShell, created `analysis.ipynb`, expanded `REPORT.md` to 5–8 pages, built `dashboard/index.html`, drafted `DEMO_SCRIPT.md`, `AI_USE_LOG.md`, `LINKEDIN_POST.md`, and rendered exact-data visuals. |

---

## 2. Key Prompts Used

1. **Prototype prompts (reconstructed from the initial draft):**
   - *"Implement chi-square on bytes, monobit, Wald–Wolfowitz runs, byte-pair serial, and lag-1 serial correlation tests from formulas in Python; test `os.urandom`, MT19937, an ANSI-C-style LCG, and synthetic broken generators at 1 MB."*
   - *"Validate monobit and runs against NIST SP 800-22 worked examples, calibrate Type I error on 500 `os.urandom` samples, and simulate power vs. bit bias against the theoretical monobit formula."*
2. **Audit & deliverables prompt:**
   - *"Analyze the project and complete the remaining deliverables: GitHub repository (code/notebook, data documentation, README with screenshots), 5–8 page Markdown report, interactive dashboard / 3-minute demo guide, 1–2 page AI-use log, and a summary post with visual."*

---

## 3. What the AI Got Wrong (or Left Incomplete / Imprecise)

Every item below is a real discrepancy identified while auditing the initial prototype bundle, draft report, and intermediate calculations:

| # | AI Claim / Output | What Was Actually Wrong or Incomplete | Severity |
|---|---|---|---|
| 1 | Draft report §2 stated NIST p-values (`0.527089`, `0.147232`) were *"from my recollection... please confirm them against the publication."* | Unverified citation—relying on LLM memory for official standards is unsafe without checking primary sources. | Medium |
| 2 | Draft report §4 claimed for `LCG low byte` at $n = 10^6$: *"every byte value appears exactly equally often, so chi-square gives p = 1.000."* | $1{,}000{,}000 \bmod 256 = 64 \neq 0$. Actually 64 values occur 3,907 times and 192 occur 3,906 times ($\chi^2 = 0.012288$, **not** `0.0`). It only rounds to `1.000` in float64. | Low–Med |
| 3 | `randtests.py` `runs()` computes `p = 0.971` for `Biased bits (P(1)=0.52)` even when `prereq_ok = False`; draft report attributed it purely to a statistical blind spot. | Omitted that NIST SP 800-22 §2.3.4 formally **aborts** the runs test when $|\pi - 0.5| \ge 2/\sqrt{N}$. At $N = 8\times 10^6$, $\tau = 0.000707$, so the biased stream exceeds the limit by **28.3×**. | Medium |
| 4 | Draft report noted `Sticky Markov bits (stay=0.55)` passed `serial_corr` (`p = 0.139`) without explanation. | Missing mechanism: packing bits MSB-first into bytes heavily dilutes bit-level correlation ($\rho = 0.10$), yielding tiny byte lag-1 correlation. | Low–Med |
| 5 | Draft report §5 cited `1.96` in the monobit power formula and labeled `shift=0` / `23` an "ANSI-C-style LCG". | Exact two-sided $z_{0.975} = 1.959964$ (hence `results.json` gives `0.049996` at $\delta=0$, not `0.050000`). Historically, ANSI C's example `rand()` shifted `>> 16` and masked `& 0x7FFF`. | Low |
| 6 | Initial **audit mental math** estimated `1103515245 mod 256 = 189`. | Caught immediately by code: **`1103515245 mod 256 = 109`** (still satisfies Hull–Dobell since $109 - 1 = 108 \equiv 0 \pmod{4}$ and $12345 \bmod 256 = 57$ is odd). | Caught live |
| 7 | Initial archive packaging: `results/run_log.txt` duplicated `results.json` (175 identical lines); draft report was only ~2 pages. | Missing real `pytest`/timing logs, no Jupyter notebook (`.ipynb`), no interactive dashboard, no `AI_USE_LOG.md`, and no summary visual card. | High (completeness) |

---

## 4. How Every Claim Was Checked and Verified

1. **Primary-Source Literature Check (NIST SP 800-22 Rev. 1a):**  
   Searched official `nist.gov` documentation for both worked examples:
   - §2.1.8 Monobit (`1011010101`): confirmed $S_{10} = 2$, $s_{\text{obs}} = 0.632455532$, $p = 0.527089$.
   - §2.3.8 Runs (`1001101011`): confirmed $\pi = 0.6$, $\tau = 0.632$, $V_{10} = 7$, $p = 0.147232$.
2. **Independent Numerical Re-Computation (PowerShell, separate from Python):**  
   Implemented `erf`, `erfc`, and normal CDF $\Phi$ from Abramowitz–Stegun coefficients and verified every key number directly against `results/results.json`:
   - NIST Monobit: `0.527089` (exact); NIST Runs: `0.147232` (exact).
   - Remainder arithmetic at $N = 10^6$: $10^6 \bmod 256 = 64$, exact $\chi^2 = 0.012288$; `Counter` excess 1s in `0..63` = `192 − 256 = −64` $\Rightarrow S = -128, z = 0.045255, p = 0.963904$ (matches `results.json`: `0.9639041877771701`!).
   - Runs prerequisite ratio: $0.02 / (2/\sqrt{8\times 10^6}) = 28.3\times$.
   - Multiple testing FWER: $1 - 0.95^5 = 0.226219$; upper-tail: $1 - 0.99^5 = 0.049010$.
   - Exact power theory at all 7 $\delta$ values: matched `results.json` (`0.049996`, `0.170066`, `0.515991`, `0.850830`, `0.979325`, `0.999973`, `1.000000`).
   - Exact $8\times 8$ MSB-first Sticky Markov covariance sum: $\text{Cov} = 4.2105$, $\text{Var} = 6{,}036.0855$, $r_1 = 0.000698$, $\mathbb{E}[z] = 0.6976$.
   - LCG modulo check: `1103515245 % 256 = 109`, `12345 % 256 = 57`, `(109 - 1) % 4 = 0` (proving period 256 via Hull–Dobell).
3. **Artifact & Schema Validation:**  
   Validated `analysis.ipynb` JSON structure (`nbformat 4.5`, 12 cells), verified live JavaScript implementations of the NIST examples inside `dashboard/index.html`, and visually inspected rendered PNG charts/screenshots to confirm exact numbers and zero clipped labels.
4. **Environment Note on Pre-Generated Results:**  
   Because Python runtime packages were unavailable during the documentation audit step, the original `results.json` was **not** claimed as re-executed—its pre-generated data was verified analytically and preserved intact.

---

## 5. Key Lesson on Using AI in Statistics

AI accelerates boilerplate coding, visualization, and writing enormously—but **subtle statistical precision is where unverified outputs break down** (recalled citations, exact vs. rounded statistics, prerequisite rules, and modulo mental math). Pairing AI generation with independent arithmetic checks and primary-source verification turned a fragile 2-page draft into a reproducible, defensible research project.
