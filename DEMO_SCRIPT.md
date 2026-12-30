# 3-Minute Demo Video Script — *Is This Random?*

**Duration:** 3:00 (180 seconds)  
**Companion App:** Open [`dashboard/index.html`](dashboard/index.html) and click **“▶ Start 3-Min Guided Demo”** (it auto-advances across the exact same 6 segments!).  
**Recording Tip:** Record at 1080p in Chrome/Edge with OBS Studio or Windows Game Bar (`Win + G`).

---

## [0:00 – 0:30] Hook, Question & Multiple Testing (Tab 1: Results Matrix)
> **On screen:** Tab 1 (`Results Matrix (E1)`) visible, Bonferroni checkbox ON.
>
> **Narration:**  
> "If a sequence of bytes looks uniform, is it actually random? In this Probability and Statistics project, I built five classical randomness tests from their formulas—chi-square on bytes, monobit, Wald–Wolfowitz runs, non-overlapping byte-pair serial, and lag-1 correlation—and tested eight generators using one megabyte each. Because we run five tests per generator, I apply Bonferroni correction at α = 0.01; without it, even true randomness produces a false alarm below 0.05 almost 23% of the time. Both `os.urandom` and Python's Mersenne Twister pass cleanly."

## [0:30 – 1:05] The Surprising Traps & Blind Spots (Tab 1: Click cells)
> **On screen:** Click `LCG low byte × chi2_bytes (1.000†)`, then `Biased bits × runs (0.971)`, then `Sticky Markov × serial_corr (0.139)`.
>
> **Narration:**  
> "Look at the weak ANSI-C-style LCG low byte. It scores `p = 1.000` on chi-square, `0.997` on monobit, and `0.995` on runs—because modulo 256 it is a full-period bijection! That's why I flag `p > 0.99` in purple as *suspiciously regular*. Only the serial pairs test (`p = 0`) and lag-1 correlation catch it. Every single test has a blind spot: pure bit bias passes raw runs (`0.971`) unless NIST's prerequisite check is enforced, and sticky Markov bits sneak past byte-level lag-1 correlation (`0.139`) because packing bits into bytes dilutes the correlation down to `0.0007`."

## [1:05 – 1:35] Validation & Type I Calibration (Tab 2: Calibration)
> **On screen:** Switch to Tab 2 (`Calibration (E2)`). Point to Wilson CI plot and NIST boxes.
>
> **Narration:**  
> "Before trusting any verdict, I validated the tests themselves. Both monobit and runs match the published NIST SP 800-22 Rev. 1a worked examples—`0.527089` and `0.147232`—and byte chi-square matches `scipy` to `1e-9`. Then I ran 500 independent 1 MB draws of `os.urandom`. Every 95% Wilson confidence interval comfortably contains 0.05, and every Kolmogorov–Smirnov uniformity test passes."

## [1:35 – 2:10] Power Analysis: Theory vs. Simulation (Tab 3: Power Explorer)
> **On screen:** Switch to Tab 3 (`Power Explorer (E3)`), slide `Sample Size` slightly, then return to default `1,000,000` so simulated points overlay.
>
> **Narration:**  
> "Next, I compared simulated power against the exact closed-form normal formula across bit biases δ from 0 to 0.005. The blue monobit simulation tracks theory almost perfectly. Notice the orange chi-square curve: because 255 degrees of freedom spread the signal across too many bins, chi-square needs about three times larger bias than monobit for the same power—while raw runs stays flat at 5%."

## [2:10 – 2:30] Sample-Size Scaling & Remainder Catch (Tab 4: LCG Scaling)
> **On screen:** Switch to Tab 4 (`LCG Scaling (E4)`).
>
> **Narration:**  
> "More data doesn't fix a blind test. As sample size grows from 1 KB to 1 MB, lag-1 correlation exposes the LCG low byte between 10⁴ and 10⁵ bytes—yet chi-square stays permanently locked at `p = 1.000` (exact χ² = 0.012288 because 1,000,000 mod 256 = 64)."

## [2:30 – 3:00] Live In-Browser Tester & Wrap-Up (Tab 5: Live Tester)
> **On screen:** Switch to Tab 5 (`Live Browser Tester`). Click **NIST Monobit Example**, then switch Source to `LCG low byte` and click **Generate & Run Tests**.
>
> **Narration:**  
> "Finally, this entire dashboard is interactive and zero-dependency. You can verify the NIST worked examples live, or generate fresh streams right in the browser. Remember: passing statistical tests only fails to reject H₀—Mersenne Twister passes easily, yet it is *not* cryptographically secure. All code, notebook, report, AI-use log, and dashboard are linked in the GitHub repo below. Thanks for watching!"
