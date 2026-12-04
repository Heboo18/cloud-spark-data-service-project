"""Plots execution time, speedup and efficiency from benchmark/results/benchmark.json.

Author: Heba Abu Al-Laban (220203135) - Faculty of IT, Islamic University of Gaza
Course: Cloud and Distributed Systems (SICT 4313), Dr. Rebhi S. Baraka
"""
import json, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "results", "benchmark.json")
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "..", "docs", "img", "speedup.png")
data = json.load(open(src))
rows = [{"n": r["n"], "mean": r["mean"]["total"], "speedup": r["speedup"]["total"],
         "efficiency": r["efficiency"]["total"]} for r in data["rows"]]
n = [r["n"] for r in rows]
fig, ax = plt.subplots(1, 3, figsize=(12, 3.8))
ax[0].bar([str(x) for x in n], [r["mean"] for r in rows], color="#7C3AED")
for i, r in enumerate(rows):
    ax[0].text(i, r["mean"], f"{r['mean']:.1f}", ha="center", va="bottom", fontsize=9)
ax[0].set_title("Average execution time (s)"); ax[0].set_xlabel("workers")
ax[1].plot(n, [r["speedup"] for r in rows], "o-", color="#EC4899", lw=2, label="measured")
ax[1].plot(n, n, "--", color="#C084FC", label="ideal (linear)")
ax[1].set_title("Speedup = T1 / Tn"); ax[1].set_xlabel("workers"); ax[1].set_xticks(n); ax[1].legend()
ax[2].plot(n, [r["efficiency"] for r in rows], "o-", color="#FB923C", lw=2)
ax[2].axhline(1, ls="--", color="#C084FC"); ax[2].set_ylim(0, 1.1)
ax[2].set_title("Efficiency = Speedup / n"); ax[2].set_xlabel("workers"); ax[2].set_xticks(n)
for a in ax:
    a.spines[["top", "right"]].set_visible(False); a.grid(alpha=.25)
fig.tight_layout(); fig.savefig(out, dpi=170)
print("saved", out)
