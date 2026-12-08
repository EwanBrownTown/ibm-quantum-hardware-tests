# Grover's search algorithm on a classical computer

This part of the project simulates Grover's quantum search algorithm in plain Python and NumPy, with no quantum hardware or quantum libraries. It shows step by step how Grover's algorithm finds a matching item. It also compares Grover with the classical search methods it is meant to beat, linear search and random search.

It's the starting point for the project's comparison of classical and quantum search. Later work will run Grover on IBM hardware and search real particle-collision data.

| File | What it is |
|---|---|
| [`code/classical_grover.py`](../../code/classical_grover.py) | The simulation: one function, `grover_search`, and a small example |
| [`code/classical_grover_figures.py`](../../code/classical_grover_figures.py) | Makes every figure on this page and prints the numbers behind them |
| `docs/classical_grover/*.png` | The figures |

## Contents

- [The search problem](#the-search-problem)
- [How Grover's algorithm works](#how-grovers-algorithm-works)
- [How many iterations?](#how-many-iterations)
- [The code](#the-code)
- [Running it](#running-it)
- [Classical search for comparison](#classical-search-for-comparison)
- [Queries: classical vs Grover](#queries-classical-vs-grover)
- [Why the simulation gives no speedup](#why-the-simulation-gives-no-speedup)
- [Limitations](#limitations)
- [Reproducing the figures](#reproducing-the-figures)
- [Further reading](#further-reading)

## The search problem

We have a list of N items and a yes/no test that says whether an item is a match. k items match, and we want to find one of them. The list has no useful order, so we can't sort it or jump to the right place. This is called *unstructured search*.

The cost is counted in **queries**, meaning how many times the yes/no test is used. In Grover's algorithm the test is called the **oracle**.

## How Grover's algorithm works

Every item gets an **amplitude**, a number whose square is the chance of picking that item at the end. On a quantum computer the amplitudes belong to the qubits' state. Here they're just a NumPy array.

1. **Start:** every amplitude is 1/√N, so every item is equally likely, like a random guess.
2. **Oracle:** flip the sign of each matching item's amplitude. This doesn't change any probability yet, because squares ignore the sign.
3. **Diffusion:** replace every amplitude a with 2 × mean − a, which reflects each amplitude about the average. The flipped match is far below the mean, so it gets pushed well above it. The other items move down slightly.
4. **Repeat** steps 2 and 3 the right number of times (see the next section).
5. **Measure:** pick one item, each with probability equal to its amplitude squared.

The figure follows a list of 16 items with one match at index 11:

![Amplitudes at the start, after the oracle, after the diffusion step, and after 3 iterations](amplitude_steps.png)

- **Start:** all 16 amplitudes are 0.25.
- **After the oracle:** the match is −0.25. The dashed line is the mean, 0.22.
- **After diffusion:** the match rises to 0.69 and the others fall to 0.19. After one iteration the chance of picking the match is 0.69² ≈ 47%, up from 1/16 ≈ 6%.
- **After 3 iterations:** the match's amplitude is 0.98, about a 96% chance.

Geometrically, each iteration is a rotation by a fixed angle 2θ, from the "all equal" state towards the "only matches" state. Nielsen & Chuang, chapter 6, explains this picture well.

## How many iterations?

With k matches out of N, define θ by sin θ = √(k/N). After r iterations the chance of finding a match is

> P(r) = sin²((2r + 1)θ)

The code uses the best whole number of iterations, r = floor(π / 4θ). That's about (π/4)√(N/k) when matches are rare.

![Chance of success against the number of iterations, for 16 and 64 items](success_vs_iterations.png)

The chance of success **rises, peaks, then falls**. Too many iterations rotate past the answer, so Grover has to stop at the right point, which means knowing roughly how many matches there are.

| N | k | Best iterations | Chance of success |
|---|---|---|---|
| 4 | 1 | 1 | 100% |
| 16 | 1 | 3 | 96.1% |
| 64 | 1 | 6 | 99.7% |
| 1,024 | 1 | 25 | 99.95% |
| 4 | 2 | 0 | 50% (no improvement possible) |

These come from the code and match the formula to within 4 × 10⁻¹⁶. When half the items match, θ = 45°, and no number of iterations helps.

## The code

```python
index, iterations, p_success = grover_search(items, is_match, seed=None)
```

| Argument | Meaning |
|---|---|
| `items` | any list |
| `is_match` | a function that returns `True` for a matching item |
| `seed` | optional, makes the random pick at the end repeatable |

| Returns | Meaning |
|---|---|
| `index` | the position picked at the end (`None` if nothing matches) |
| `iterations` | how many Grover iterations were used |
| `p_success` | the total chance that the pick was a match |

What happens inside:

1. Apply `is_match` to every item, to find which amplitudes the oracle flips.
2. Set all amplitudes to 1/√N and work out the best number of iterations.
3. Run the loop: `amplitudes[marked] *= -1`, then `amplitudes = 2 * amplitudes.mean() - amplitudes`.
4. Square the amplitudes and pick one index at random with those probabilities.

The list doesn't have to have a power-of-2 length, which a quantum computer would need.

**The result can be wrong.** About 4% of the time at N = 16, it picks an item that doesn't match. In practice you check the answer with one more query and run again if it's wrong.

## Running it

Needs Python 3 and NumPy.

```bash
python code/classical_grover.py
```

```
Data: [473, 511, 755, 950, 34, 144, 822, 948, 249, 311, 869, 423, 273, 827, 256, 409]
Looking for: 423
Grover iterations: 3
Chance of finding a match: 0.961
Found index 11 (value 423), correct: True
```

To use it on your own data:

```python
from classical_grover import grover_search

masses = [3.1, 91.2, 9.4, 45.0, 0.8, 12.3, 60.1, 2.2]
index, iterations, p = grover_search(masses, lambda m: 81 < m < 101)
```

The final pick is random. Running the example 2000 times with different seeds gives this:

![Predicted and measured probability of picking each item in the example search](final_distribution.png)

The match was picked in 95.9% of the 2000 runs, against 96.1% predicted. The difference is well within random variation, since the standard error is about 0.4%.

## Classical search for comparison

**Linear search** checks items in the order they're stored and stops at the first match.

- It takes 1 query at best and N − k + 1 at worst.
- The cost depends entirely on where the match happens to be stored.

**Random search** removes the dependence on storage order. It comes in two forms.

- **Shuffle, then scan (without replacement).**
  - It needs (N + 1)/(k + 1) queries on average, about N/2 for one match, and N − k + 1 at worst. It always finishes.
  - No classical method can do better on unstructured data, so this is the fair classical baseline.
- **Random guessing (with replacement).**
  - Each guess succeeds with probability k/N, so it needs N/k guesses on average, and the worst case has no limit.
  - This is what measuring the "all equal" starting state with no Grover iterations would give.
  - Grover's job is to raise the chance of success per attempt from k/N to nearly 1.

If the data *can* be sorted or indexed, classical search wins outright. Binary search needs about log₂N queries and a hash table needs 1. Grover's advantage applies to unstructured search only.

## Queries: classical vs Grover

![Queries needed to find one match against list size, on log scales](queries_vs_n.png)

- **The dots** are measured averages from 2000 shuffle-and-scan searches at each size. They sit on the (N + 1)/2 line, for example 496.8 at N = 1024 against 512.5 predicted.
- **Grover's line** grows with √N instead of N, so the gap widens quickly. At N = 2²⁰ (about a million items), shuffle-and-scan needs 524,288 queries on average and Grover needs 804 iterations.
- **This is the quadratic speedup.** Bennett, Bernstein, Brassard & Vazirani (1997) proved that no quantum algorithm can do better than about √N for this problem.

## Why the simulation gives no speedup

![Time per search for linear search and for the Grover simulation](runtime.png)

On a classical computer the simulation is **slower** than a simple linear search. On the author's laptop it was 12 to 13 times slower at N = 262,144: roughly 250 ms against roughly 20 ms. The timings vary between runs and machines, so treat the numbers as a rough guide.

There are two reasons.

1. **Building the oracle is a full scan.** The code applies `is_match` to every item before it starts, which is already N queries.
2. **Each iteration touches all N amplitudes.** About √N iterations of N operations each gives about N√N work in total.

A quantum computer applies the oracle and the diffusion step to all N amplitudes at once, which is where the √N advantage comes from. The simulation shows the algorithm's behaviour exactly, including the probabilities, the best iteration count and the overshoot, but not its speed.

## Limitations

- **No noise.** Real quantum hardware has gate and readout errors, which lower the chance of success as N grows. Measuring that drop on IBM hardware is the next step of the project.
- **The oracle is built from stored data.** On real hardware the cost of loading classical data into a quantum computer can cancel the speedup. This matters for searching real datasets.
- **The number of matches must be known** to choose the iteration count. Boyer, Brassard, Høyer & Tapp (1998) give a version for when it isn't.
- **Memory:** the simulation holds N amplitudes, which is fine up to millions of items.

## Reproducing the figures

```bash
pip install numpy matplotlib
python code/classical_grover_figures.py
```

This rewrites the five PNG files in `docs/classical_grover/` and prints the measured values used on this page. It takes about 20 seconds. Everything is seeded and repeats exactly, except the timing figure, which depends on the computer.

## Further reading

- L. K. Grover (1996), "A fast quantum mechanical algorithm for database search", *Proc. 28th ACM Symposium on Theory of Computing*, 212–219. arXiv: quant-ph/9605043.
- L. K. Grover (1997), "Quantum mechanics helps in searching for a needle in a haystack", *Physical Review Letters* 79, 325.
- M. A. Nielsen & I. L. Chuang (2010), *Quantum Computation and Quantum Information*, 10th anniversary edition, Cambridge University Press, chapter 6.
- M. Boyer, G. Brassard, P. Høyer & A. Tapp (1998), "Tight bounds on quantum searching", *Fortschritte der Physik* 46, 493–505.
- C. H. Bennett, E. Bernstein, G. Brassard & U. Vazirani (1997), "Strengths and weaknesses of quantum computing", *SIAM Journal on Computing* 26, 1510–1523.
- G. Brassard, P. Høyer, M. Mosca & A. Tapp (2002), "Quantum amplitude amplification and estimation", *Contemporary Mathematics* 305, 53–74.
- G. F. Viamontes, I. L. Markov & J. P. Hayes (2005), "Is quantum search practical?", *Computing in Science & Engineering* 7(3), 62–70.
