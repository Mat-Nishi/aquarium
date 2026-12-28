import numpy as np
import pytest

from aquarium.backprop import Adam, gradients, mean_squared_error, pack, trace, unpack
from aquarium.brain import BrainShape, forward, random_genomes
from aquarium.simulation import FISH_BRAIN

SMALL = BrainShape(inputs=3, hidden=4, outputs=2)


def test_unpacking_follows_the_genome_layout_of_evolved_brains():
    genome = np.arange(float(SMALL.genome_size))

    layers = unpack(SMALL, genome)

    assert layers.hidden_weights.shape == (4, 3)
    assert layers.hidden_weights[1, 0] == 3
    assert layers.hidden_biases[0] == 12
    assert layers.output_weights.shape == (2, 4)
    assert layers.output_biases.tolist() == [24, 25]
    np.testing.assert_array_equal(pack(layers), genome)


def test_trace_gives_the_same_outputs_as_the_evolved_brains():
    rng = np.random.default_rng(0)
    genome = random_genomes(FISH_BRAIN, (), rng)
    inputs = rng.uniform(-1, 1, size=(50, FISH_BRAIN.inputs))

    seen = trace(FISH_BRAIN, genome, inputs)

    np.testing.assert_allclose(seen.outputs, forward(FISH_BRAIN, genome, inputs))
    assert seen.hidden.shape == (50, FISH_BRAIN.hidden)


def test_error_matches_the_worked_example():
    assert mean_squared_error(np.array([[0.1, 0.5]]), np.array([[0.6, 0.2]])) == pytest.approx(0.17)


def test_gradients_match_the_hand_worked_example():
    shape = BrainShape(inputs=2, hidden=2, outputs=1)
    genome = np.array([1.0, -1.0, 0.5, 0.5, 0.0, 0.25, 1.0, -1.0, 0.1])

    error, slope = gradients(shape, genome, np.array([[1.0, 0.5]]), np.array([[0.5]]))

    assert error == pytest.approx(0.4856, abs=1e-4)
    assert slope[8] == pytest.approx(-1.3397, abs=1e-4)
    assert slope[6] == pytest.approx(-0.6191, abs=1e-4)
    assert slope[0] == pytest.approx(-1.0536, abs=1e-4)


@pytest.mark.parametrize("shape", [SMALL, FISH_BRAIN])
def test_gradients_agree_with_nudging_each_weight(shape):
    rng = np.random.default_rng(1)
    genome = random_genomes(shape, (), rng) + rng.normal(scale=0.1, size=shape.genome_size)
    inputs = rng.uniform(-1, 1, size=(16, shape.inputs))
    targets = rng.uniform(-1, 1, size=(16, shape.outputs))
    nudge = 1e-6

    _, slope = gradients(shape, genome, inputs, targets)

    for gene in range(shape.genome_size):
        up, down = genome.copy(), genome.copy()
        up[gene] += nudge
        down[gene] -= nudge
        rise = mean_squared_error(trace(shape, up, inputs).outputs, targets) - mean_squared_error(
            trace(shape, down, inputs).outputs, targets
        )
        assert slope[gene] == pytest.approx(rise / (2 * nudge), abs=1e-7)


def test_adam_walks_downhill_to_the_lowest_point():
    target = np.array([3.0, -2.0, 0.5])
    genome = np.zeros(3)
    optimiser = Adam(learning_rate=0.05)

    for _ in range(1000):
        genome = optimiser.step(genome, 2 * (genome - target))

    np.testing.assert_allclose(genome, target, atol=1e-3)
