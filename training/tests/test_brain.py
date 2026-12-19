import numpy as np
import pytest

from aquarium.brain import BrainShape, forward


def test_genome_size_counts_weights_and_biases():
    assert BrainShape(inputs=20, hidden=12, outputs=2).genome_size == 278


def test_forward_matches_hand_worked_example():
    shape = BrainShape(inputs=2, hidden=2, outputs=1)
    genome = np.array(
        [
            *[1.0, -1.0],  # weights into hidden neuron 1
            *[0.5, 0.5],  # weights into hidden neuron 2
            *[0.0, 0.25],  # hidden biases
            *[1.0, -1.0],  # weights into the output neuron
            0.1,  # output bias
        ]
    )

    output = forward(shape, genome, np.array([1.0, 0.5]))

    assert output == pytest.approx([-0.1969], abs=1e-4)


def test_batch_gives_each_fish_its_own_brain():
    shape = BrainShape(inputs=4, hidden=3, outputs=2)
    rng = np.random.default_rng(0)
    genomes = rng.normal(size=(5, 6, shape.genome_size))
    inputs = rng.normal(size=(5, 6, shape.inputs))

    batched = forward(shape, genomes, inputs)

    assert batched.shape == (5, 6, 2)
    for tank, fish in np.ndindex(5, 6):
        alone = forward(shape, genomes[tank, fish], inputs[tank, fish])
        np.testing.assert_allclose(batched[tank, fish], alone)


def test_wrong_sizes_are_rejected():
    shape = BrainShape(inputs=2, hidden=2, outputs=1)

    with pytest.raises(ValueError, match="genes"):
        forward(shape, np.zeros(shape.genome_size + 1), np.zeros(2))
    with pytest.raises(ValueError, match="inputs"):
        forward(shape, np.zeros(shape.genome_size), np.zeros(3))
