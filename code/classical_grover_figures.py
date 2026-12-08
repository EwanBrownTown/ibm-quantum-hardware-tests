import math
import random
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np

from classical_grover import grover_search

OUT = Path(__file__).resolve().parent.parent / "docs" / "classical_grover"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"

plt.rcParams.update({
    "figure.dpi": 150, "font.size": 10, "text.color": INK,
    "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "axes.titlecolor": INK,
    "axes.titlesize": 11, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "xtick.color": INK2, "ytick.color": INK2, "legend.frameon": False,
    "lines.linewidth": 2,
})


def grover_steps(n, marked, iterations):
    amplitudes = np.full(n, 1 / math.sqrt(n))
    steps = [("Start: all equal", amplitudes.copy())]
    for i in range(1, iterations + 1):
        amplitudes[marked] *= -1
        steps.append((f"Iteration {i}: after oracle", amplitudes.copy()))
        amplitudes = 2 * amplitudes.mean() - amplitudes
        steps.append((f"Iteration {i}: after diffusion", amplitudes.copy()))
    return steps


def success_probability(n, k, r):
    theta = math.asin(math.sqrt(k / n))
    return math.sin((2 * r + 1) * theta) ** 2


def demo_data():
    rng = np.random.default_rng(1)
    data = rng.integers(0, 1000, size=16).tolist()
    return data, data[11]


def amplitude_figure():
    data, target = demo_data()
    marked = np.array([x == target for x in data])
    steps = grover_steps(16, marked, 3)
    chosen = [steps[0], steps[1], steps[2], steps[-1]]
    colors = [ORANGE if m else BLUE for m in marked]

    fig, axes = plt.subplots(1, 4, figsize=(13, 3.2), sharey=True)
    for ax, (title, amps) in zip(axes, chosen):
        ax.bar(range(16), amps, color=colors, width=0.8, edgecolor="white", linewidth=1)
        ax.axhline(0, color=AXIS, linewidth=1)
        if "oracle" in title:
            ax.axhline(amps.mean(), color=INK2, linestyle="--", linewidth=1)
            title += "\n(dashed line = mean)"
        ax.set_title(title)
        ax.set_xticks([0, 5, 11, 15])
        ax.set_xlabel("Item index")
        ax.grid(axis="x", visible=False)
    axes[-1].set_title("After 3 iterations")
    axes[0].set_ylabel("Amplitude")
    fig.legend(handles=[Patch(color=BLUE, label="Other items"), Patch(color=ORANGE, label="Match (index 11)")],
               loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.08))
    fig.tight_layout()
    fig.savefig(OUT / "amplitude_steps.png", bbox_inches="tight")
    plt.close(fig)


def success_figure():
    fig, ax = plt.subplots(figsize=(7, 3.6))
    for n, color in [(16, BLUE), (64, ORANGE)]:
        rs = np.arange(0, 26)
        ps = [success_probability(n, 1, r) for r in rs]
        best = math.floor(math.pi / (4 * math.asin(math.sqrt(1 / n))))
        ax.plot(rs, ps, color=color, marker="o", markersize=4, label=f"N = {n}")
        ax.plot(best, success_probability(n, 1, best), "o", color=color, markersize=9,
                markeredgecolor="white", markeredgewidth=2)
        ax.annotate(f"best: {best} iterations", (best, success_probability(n, 1, best)),
                    xytext=(-20, 12), textcoords="offset points", fontsize=8, color=INK2)
    ax.set_xlabel("Grover iterations")
    ax.set_ylabel("Chance of finding the match")
    ax.set_ylim(0, 1.18)
    ax.set_title("Chance of success rises, peaks, then falls (one match)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2)
    fig.tight_layout()
    fig.savefig(OUT / "success_vs_iterations.png", bbox_inches="tight")
    plt.close(fig)


def distribution_figure(samples=2000):
    data, target = demo_data()
    marked = np.array([x == target for x in data])
    probs = grover_steps(16, marked, 3)[-1][1] ** 2
    _, _, p_success = grover_search(data, lambda x: x == target)
    assert abs(probs[marked].sum() - p_success) < 1e-12

    found = [grover_search(data, lambda x: x == target, seed=s)[0] for s in range(samples)]
    measured = np.bincount(found, minlength=16) / samples

    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.bar(range(16), probs, color=[ORANGE if m else BLUE for m in marked], width=0.8,
           edgecolor="white", linewidth=1, label="Predicted")
    ax.plot(range(16), measured, "o", color=INK, markersize=5, label=f"Measured ({samples} runs)")
    ax.annotate(f"{probs[11]:.3f} predicted\n{measured[11]:.3f} measured", (11, probs[11]),
                xytext=(-95, -30), textcoords="offset points", fontsize=8, color=INK2)
    ax.set_xticks(range(16))
    ax.set_xlabel("Item index")
    ax.set_ylabel("Probability of being picked")
    ax.set_title("Example search: 16 items, match at index 11, 3 iterations")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "final_distribution.png", bbox_inches="tight")
    plt.close(fig)
    return measured[11]


def shuffle_scan_queries(n, target, rng):
    order = list(range(n))
    rng.shuffle(order)
    return order.index(target) + 1


def queries_figure(trials=2000):
    rng = random.Random(3)
    ns = 2 ** np.arange(2, 21)
    measured_ns = 2 ** np.arange(2, 13)
    measured = [np.mean([shuffle_scan_queries(int(n), rng.randrange(n), rng) for _ in range(trials)])
                for n in measured_ns]
    grover = [math.floor(math.pi / (4 * math.asin(math.sqrt(1 / n)))) for n in ns]

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(ns, ns, color=BLUE, label="Random guessing: N")
    ax.plot(ns, (ns + 1) / 2, color=ORANGE, label="Shuffle and scan: (N + 1)/2")
    ax.plot(measured_ns, measured, "o", color=ORANGE, markersize=6, markeredgecolor="white",
            label=f"Shuffle and scan, measured ({trials} runs each)")
    ax.plot(ns, grover, color=AQUA, label="Grover iterations: about (π/4)√N")
    ax.set_xscale("log", base=2)
    ax.set_yscale("log", base=10)
    ax.set_xlabel("Number of items, N")
    ax.set_ylabel("Queries to find one match")
    ax.set_title("Queries needed for one match among N items")
    ax.annotate(f"At N = 2²⁰: {(2**20 + 1) / 2:,.0f} queries (shuffle and scan)\nvs {grover[-1]} Grover iterations",
                (ns[-1], grover[-1]), xytext=(-160, -75), textcoords="offset points", fontsize=8, color=INK2)
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "queries_vs_n.png", bbox_inches="tight")
    plt.close(fig)
    return dict(zip(measured_ns.tolist(), measured))


def linear_search(items, is_match):
    for i, x in enumerate(items):
        if is_match(x):
            return i
    return None


def best_time(fn, repeats):
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        fn()
        times.append(time.perf_counter() - start)
    return min(times)


def runtime_figure():
    ns = 2 ** np.arange(4, 19, 2)
    linear, grover = [], []
    for n in ns:
        n = int(n)
        items = list(range(n))
        target = n // 2
        is_match = lambda x: x == target
        repeats = 5 if n <= 2 ** 14 else 2
        linear.append(best_time(lambda: linear_search(items, is_match), repeats))
        grover.append(best_time(lambda: grover_search(items, is_match, seed=0), repeats))

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(ns, linear, color=BLUE, marker="o", markersize=5, label="Linear search (plain Python)")
    ax.plot(ns, grover, color=ORANGE, marker="o", markersize=5, label="Grover simulated with NumPy")
    ax.set_xscale("log", base=2)
    ax.set_yscale("log", base=10)
    ax.set_xlabel("Number of items, N")
    ax.set_ylabel("Time per search (seconds)")
    ax.set_title("On a classical computer the simulation is slower, not faster")
    ax.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(OUT / "runtime.png", bbox_inches="tight")
    plt.close(fig)
    return dict(zip(ns.tolist(), zip(linear, grover)))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    amplitude_figure()
    success_figure()
    print("Measured success at N = 16:", distribution_figure())
    print("Shuffle-and-scan mean queries:", {k: round(v, 1) for k, v in queries_figure().items()})
    for n, (lin, gro) in runtime_figure().items():
        print(f"N = {n:>6}: linear {lin * 1e3:9.3f} ms, Grover simulation {gro * 1e3:9.3f} ms")
    print("Figures saved to", OUT)
