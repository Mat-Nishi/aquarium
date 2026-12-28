from dataclasses import dataclass

import numpy as np

from aquarium.brain import BrainShape


@dataclass(frozen=True)
class Layers:
    hidden_weights: np.ndarray
    hidden_biases: np.ndarray
    output_weights: np.ndarray
    output_biases: np.ndarray


@dataclass(frozen=True)
class Trace:
    inputs: np.ndarray
    hidden: np.ndarray
    outputs: np.ndarray


def unpack(shape: BrainShape, genome: np.ndarray) -> Layers:
    if genome.shape != (shape.genome_size,):
        raise ValueError(f"expected one genome of {shape.genome_size} genes, got {genome.shape}")
    sizes = [
        shape.hidden * shape.inputs,
        shape.hidden,
        shape.outputs * shape.hidden,
        shape.outputs,
    ]
    hidden_weights, hidden_biases, output_weights, output_biases = np.split(
        genome, np.cumsum(sizes)[:-1]
    )
    return Layers(
        hidden_weights.reshape(shape.hidden, shape.inputs),
        hidden_biases,
        output_weights.reshape(shape.outputs, shape.hidden),
        output_biases,
    )


def pack(layers: Layers) -> np.ndarray:
    return np.concatenate(
        [
            layers.hidden_weights.ravel(),
            layers.hidden_biases,
            layers.output_weights.ravel(),
            layers.output_biases,
        ]
    )


def trace(shape: BrainShape, genome: np.ndarray, inputs: np.ndarray) -> Trace:
    layers = unpack(shape, genome)
    hidden = np.tanh(inputs @ layers.hidden_weights.T + layers.hidden_biases)
    outputs = np.tanh(hidden @ layers.output_weights.T + layers.output_biases)
    return Trace(inputs, hidden, outputs)


def mean_squared_error(outputs: np.ndarray, targets: np.ndarray) -> float:
    return float(np.mean((outputs - targets) ** 2))


def gradients(
    shape: BrainShape, genome: np.ndarray, inputs: np.ndarray, targets: np.ndarray
) -> tuple[float, np.ndarray]:
    layers = unpack(shape, genome)
    seen = trace(shape, genome, inputs)

    outputs_slope = 2 * (seen.outputs - targets) / targets.size
    output_sums_slope = outputs_slope * (1 - seen.outputs**2)
    hidden_slope = output_sums_slope @ layers.output_weights
    hidden_sums_slope = hidden_slope * (1 - seen.hidden**2)

    slopes = Layers(
        hidden_weights=hidden_sums_slope.T @ seen.inputs,
        hidden_biases=hidden_sums_slope.sum(axis=0),
        output_weights=output_sums_slope.T @ seen.hidden,
        output_biases=output_sums_slope.sum(axis=0),
    )
    return mean_squared_error(seen.outputs, targets), pack(slopes)


@dataclass
class Adam:
    learning_rate: float = 0.003
    momentum: float = 0.9
    scale_memory: float = 0.999
    steps: int = 0
    average: np.ndarray | None = None
    average_square: np.ndarray | None = None

    def step(self, genome: np.ndarray, slope: np.ndarray) -> np.ndarray:
        if self.average is None or self.average_square is None:
            self.average = np.zeros_like(genome)
            self.average_square = np.zeros_like(genome)
        self.steps += 1
        self.average = self.momentum * self.average + (1 - self.momentum) * slope
        self.average_square = (
            self.scale_memory * self.average_square + (1 - self.scale_memory) * slope**2
        )
        average = self.average / (1 - self.momentum**self.steps)
        average_square = self.average_square / (1 - self.scale_memory**self.steps)
        return genome - self.learning_rate * average / (np.sqrt(average_square) + 1e-8)
