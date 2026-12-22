export interface BrainShape {
  readonly inputs: number;
  readonly hidden: number;
  readonly outputs: number;
}

export function genomeSize(shape: BrainShape): number {
  return shape.hidden * (shape.inputs + 1) + shape.outputs * (shape.hidden + 1);
}

export function forward(
  shape: BrainShape,
  genome: ArrayLike<number>,
  inputs: ArrayLike<number>,
): number[] {
  if (genome.length !== genomeSize(shape)) {
    throw new Error(`expected ${genomeSize(shape)} genes, got ${genome.length}`);
  }
  const hidden = layer(genome, 0, inputs, shape.hidden);
  return layer(genome, shape.hidden * (shape.inputs + 1), hidden, shape.outputs);
}

function layer(
  genome: ArrayLike<number>,
  start: number,
  inputs: ArrayLike<number>,
  neurons: number,
): number[] {
  const biases = start + neurons * inputs.length;
  const outputs: number[] = [];
  for (let n = 0; n < neurons; n++) {
    let sum = 0;
    for (let i = 0; i < inputs.length; i++) {
      sum += genome[start + n * inputs.length + i]! * inputs[i]!;
    }
    outputs.push(Math.tanh(sum + genome[biases + n]!));
  }
  return outputs;
}
