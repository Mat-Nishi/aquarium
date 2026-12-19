"""Feed-forward neural network that steers a fish."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class BrainShape:
    """Layer sizes of a network with one hidden layer."""

    inputs: int
    hidden: int
    outputs: int

    @property
    def genome_size(self) -> int:
        hidden_layer = self.inputs * self.hidden + self.hidden
        output_layer = self.hidden * self.outputs + self.outputs
        return hidden_layer + output_layer


def forward(shape: BrainShape, genomes: np.ndarray, inputs: np.ndarray) -> np.ndarray:
    """Run each brain on its own inputs.

    Shapes: genomes (..., genome_size), inputs (..., inputs) -> (..., outputs).
    Genome layout: hidden weights, hidden biases, output weights, output biases.
    """
    if genomes.shape[-1] != shape.genome_size:
        raise ValueError(f"expected {shape.genome_size} genes, got {genomes.shape[-1]}")
    if inputs.shape[-1] != shape.inputs:
        raise ValueError(f"expected {shape.inputs} inputs, got {inputs.shape[-1]}")

    split = shape.hidden * (shape.inputs + 1)
    hidden = _layer(genomes[..., :split], inputs, shape.hidden)
    return _layer(genomes[..., split:], hidden, shape.outputs)


def _layer(genes: np.ndarray, inputs: np.ndarray, neurons: int) -> np.ndarray:
    weight_count = neurons * inputs.shape[-1]
    weights = genes[..., :weight_count].reshape(*genes.shape[:-1], neurons, inputs.shape[-1])
    biases = genes[..., weight_count:]
    return np.tanh(np.einsum("...ni,...i->...n", weights, inputs) + biases)
