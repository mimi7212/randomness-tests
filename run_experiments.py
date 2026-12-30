import json, os, time
import numpy as np
from scipy.stats import kstest, norm, binomtest
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import randtests as rt
from generators import GENERATORS, urandom

N = 1_000_000                       # bytes per sample
ALPHA = 0.01                        # Bonferroni: 0.05 / 5 tests
OUT = {}

# ---- E1: main battery -------------------------------------------------------
E1 = {}
for name, g in GENERATORS.items():
    E1[name] = rt.battery(g(N))
OUT["E1"] = E1

# ---- E2: Type I error calibration (os.urandom must be rejected ~alpha of the time)
REPS = 500
P = {t: [] for t in rt.TESTS}
for _ in range(REPS):
    for t, p in rt.battery(urandom(N)).items():
        P[t].append(p)
E2 = {}
for t, ps in P.items():
    ps = np.array(ps)
    k = int((ps < 0.05).sum())
    lo, hi = binomtest(k, REPS, 0.05).proportion_ci(0.95, method="wilson")
    E2[t] = {"reject_rate_05": k / REPS, "ci": [lo, hi], "ks_p": float(kstest(ps, "uniform").pvalue)}
OUT["E2"] = E2
fig, ax = plt.subplots(1, 5, figsize=(14, 2.6), sharey=True)
for a, t in zip(ax, rt.TESTS):
    a.hist(P[t], bins=10, range=(0, 1), color="#4C78A8"); a.set_title(t, fontsize=9); a.set_xlabel("p-value")
ax[0].set_ylabel("count"); fig.suptitle(f"p-values of os.urandom ({REPS} samples of 1 MB) - should be ~uniform", fontsize=10)
fig.tight_layout(); fig.savefig("results/fig_pvalue_hist.png", dpi=130); plt.close(fig)

# ---- E3: power vs bias, simulation vs theory --------------------------------
nbits = 1_000_000; PR = 300
deltas = [0, 0.0005, 0.001, 0.0015, 0.002, 0.003, 0.005]
rng = np.random.default_rng(42)
E3 = []
for d in deltas:
    hit = {"monobit": 0, "runs": 0, "chi2_bytes": 0}
    for _ in range(PR):
        bits = (rng.random(nbits) < 0.5 + d).astype(np.uint8)
        data = np.packbits(bits).tobytes()
        hit["monobit"] += rt.monobit(bits)["p"] < 0.05
        hit["runs"] += rt.runs(bits)["p"] < 0.05
        hit["chi2_bytes"] += rt.chi_square_bytes(data)["p"] < 0.05
    theory = float(norm.cdf(2 * np.sqrt(nbits) * d - 1.96) + norm.cdf(-2 * np.sqrt(nbits) * d - 1.96))
    E3.append({"delta": d, **{k: v / PR for k, v in hit.items()}, "monobit_theory": theory})
OUT["E3"] = E3
fig, ax = plt.subplots(figsize=(6, 3.6))
ax.plot(deltas, [r["monobit"] for r in E3], "o-", label="monobit (simulated)")
ax.plot(deltas, [r["monobit_theory"] for r in E3], "k--", label="monobit (theory)")
ax.plot(deltas, [r["chi2_bytes"] for r in E3], "s-", label="chi-square bytes")
ax.plot(deltas, [r["runs"] for r in E3], "^-", label="runs")
ax.set_xlabel("bias delta  (P(1)=0.5+delta), n=10^6 bits"); ax.set_ylabel("power at alpha=0.05"); ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig("results/fig_power.png", dpi=130); plt.close(fig)

# ---- E4: how much LCG-low-byte data is needed? ------------------------------
from generators import lcg_low
E4 = {}
for n in [1_000, 10_000, 100_000, 1_000_000]:
    d = lcg_low(n); b = rt.to_bits(d)
    E4[n] = {"chi2_bytes": rt.chi_square_bytes(d)["p"], "runs": rt.runs(b)["p"], "serial_corr": rt.serial_corr(d)["p"]}
OUT["E4"] = E4

json.dump(OUT, open("results/results.json", "w"), indent=1)
print(json.dumps(OUT, indent=1))
