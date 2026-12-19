import numpy as np
import pytest

from aquarium.brain import BrainShape, forward, random_genomes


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


def test_random_genomes_are_reproducible_and_varied():
    shape = BrainShape(inputs=20, hidden=12, outputs=2)

    first = random_genomes(shape, (4, 3), np.random.default_rng(7))
    second = random_genomes(shape, (4, 3), np.random.default_rng(7))

    assert first.shape == (4, 3, shape.genome_size)
    np.testing.assert_array_equal(first, second)
    assert not np.array_equal(first[0, 0], first[0, 1])


def test_random_genomes_scale_weights_by_layer_and_zero_biases():
    shape = BrainShape(inputs=20, hidden=12, outputs=2)

    genomes = random_genomes(shape, (5000,), np.random.default_rng(0))

    assert genomes[:, :240].std() == pytest.approx(20**-0.5, rel=0.02)
    assert np.all(genomes[:, 240:252] == 0)
    assert genomes[:, 252:276].std() == pytest.approx(12**-0.5, rel=0.02)
    assert np.all(genomes[:, 276:] == 0)


def test_random_brains_respond_without_saturating():
    shape = BrainShape(inputs=20, hidden=12, outputs=2)
    rng = np.random.default_rng(0)
    genomes = random_genomes(shape, (2000,), rng)

    outputs = np.abs(forward(shape, genomes, rng.uniform(-1, 1, size=(2000, 20))))

    assert outputs.mean() > 0.2
    assert (outputs > 0.95).mean() < 0.05
