import math

import numpy as np


def grover_search(items, is_match, seed=None):
    n = len(items)
    marked = np.array([bool(is_match(x)) for x in items])
    k = int(marked.sum())
    if k == 0:
        return None, 0, 0.0

    amplitudes = np.full(n, 1 / math.sqrt(n))
    iterations = math.floor(math.pi / (4 * math.asin(math.sqrt(k / n))))

    for _ in range(iterations):
        amplitudes[marked] *= -1                       # oracle: flip the sign of matches
        amplitudes = 2 * amplitudes.mean() - amplitudes  # diffusion: reflect about the mean

    probabilities = amplitudes ** 2
    rng = np.random.default_rng(seed)
    index = int(rng.choice(n, p=probabilities / probabilities.sum()))
    return index, iterations, float(probabilities[marked].sum())


if __name__ == "__main__":
    rng = np.random.default_rng(1)
    data = rng.integers(0, 1000, size=16).tolist()
    target = data[11]

    index, iterations, p_success = grover_search(data, lambda x: x == target, seed=2)

    print("Data:", data)
    print("Looking for:", target)
    print("Grover iterations:", iterations)
    print(f"Chance of finding a match: {p_success:.3f}")
    print(f"Found index {index} (value {data[index]}), correct: {data[index] == target}")
