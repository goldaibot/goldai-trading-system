"""Small, dependency-free logistic model for chronological research."""
import math


def features(bars, lookback=5):
    if lookback < 2:
        raise ValueError("lookback must be at least 2")
    returns = [0.0] + [math.log(b.close / a.close) for a, b in zip(bars, bars[1:])]
    rows = []
    for i in range(lookback, len(bars)):
        window = returns[i - lookback + 1:i + 1]
        mean = sum(window) / lookback
        volatility = math.sqrt(sum((v - mean) ** 2 for v in window) / lookback)
        rows.append((i, (1.0, returns[i] * 100, mean * 100, volatility * 100)))
    return rows


def probability(weights, row):
    score = max(-60.0, min(60.0, sum(w * x for w, x in zip(weights, row))))
    return 1 / (1 + math.exp(-score))


def fit_model(samples, epochs=200, learning_rate=0.05):
    """Fit logistic weights on (feature row, binary label) pairs."""
    if not samples or epochs < 1 or not 0 < learning_rate <= 1:
        raise ValueError("Invalid training samples or settings")
    weights = [0.0] * 4
    for _ in range(epochs):
        gradient = [0.0] * 4
        for row, label in samples:
            error = probability(weights, row) - label
            for j, x in enumerate(row):
                gradient[j] += error * x
        weights = [w - learning_rate * g / len(samples) for w, g in zip(weights, gradient)]
    return weights


def evaluate_model(bars, lookback=5, train_fraction=0.7, epochs=200, learning_rate=0.05):
    """Fit on earlier bars and score later bars using next-close direction."""
    if not 0 < train_fraction < 1 or epochs < 1 or not 0 < learning_rate <= 1:
        raise ValueError("Invalid training settings")
    samples = [(i, row, float(bars[i + 1].close > bars[i].close))
               for i, row in features(bars, lookback) if i + 1 < len(bars)]
    split = int(len(samples) * train_fraction)
    # Exclude the boundary label so training never uses the first test close.
    train, test = samples[:max(0, split - 1)], samples[split:]
    if not train or not test:
        raise ValueError("Insufficient bars for chronological training and testing")
    weights = fit_model([(row, label) for _, row, label in train], epochs, learning_rate)
    correct = sum((probability(weights, row) >= 0.5) == bool(y) for _, row, y in test)
    return {"weights": weights, "train_samples": len(train), "test_samples": len(test),
            "test_accuracy": correct / len(test),
            "test_up_baseline": sum(y for _, _, y in test) / len(test)}
