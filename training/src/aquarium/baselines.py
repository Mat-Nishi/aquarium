import numpy as np

from aquarium.simulation import FISH_BRAIN


def food_chaser() -> np.ndarray:
    hidden_weights = np.zeros((FISH_BRAIN.hidden, FISH_BRAIN.inputs))
    hidden_weights[0, :5] = [-2, -1, 0, 1, 2]  # food seen from left to right
    output_weights = np.zeros((FISH_BRAIN.outputs, FISH_BRAIN.hidden))
    output_weights[0, 0] = 3  # turn
    hidden_biases = np.zeros(FISH_BRAIN.hidden)
    output_biases = np.zeros(FISH_BRAIN.outputs)
    return np.concatenate(
        [hidden_weights.ravel(), hidden_biases, output_weights.ravel(), output_biases]
    )
