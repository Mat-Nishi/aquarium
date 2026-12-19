from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class BrainShape:
    inputs: int
    hidden: int
    outputs: int

    @property
    def genome_size(self) -> int:
        hidden_layer = self.inputs * self.hidden + self.hidden
        output_layer = self.hidden * self.outputs + self.outputs
        return hidden_layer + output_layer


def random_genomes(
    shape: BrainShape, size: tuple[int, ...], rng: np.random.Generator
) -> np.ndarray:
    spread = np.concatenate(
        [
            np.full(shape.inputs * shape.hidden, shape.inputs**-0.5),  # hidden weights
            np.zeros(shape.hidden),  # hidden biases
            np.full(shape.hidden * shape.outputs, shape.hidden**-0.5),  # output weights
            np.zeros(shape.outputs),  # output biases
        ]
    )
    return rng.normal(size=(*size, shape.genome_size)) * spread


def forward(shape: BrainShape, genomes: np.ndarray, inputs: np.ndarray) -> np.ndarray:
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
