# Neural Aquarium

A simulated aquarium where every fish is steered by its own small neural network.
No behaviour is scripted: species differ only in their bodies, senses and diets,
and evolution has to work out the rest.

**[Try the live demo](https://aquarium.nishisys.dev)**

> **Status:** early development. The project skeleton is in place and the
> simulation is being built.

## How it works

Fish are trained in Python, then their network weights are exported to a browser
viewer that runs the simulation live. Both sides read the same constants from
`shared/`.

| Folder | Contents |
| --- | --- |
| `shared/` | Constants used by both the trainer and the viewer |
| `training/` | Python simulation and evolution |
| `web/` | TypeScript viewer |
| `docs/` | [Experiment results](docs/experiments.md) |

## Roadmap

- [x] Neural network written from scratch in NumPy
- [x] Tank physics and fish senses
- [x] Minnows that evolve to find food
- [x] Live browser demo
- [ ] Predators and bottom feeders that evolve together
- [ ] Brain inspector and generation slider
- [ ] Reinforcement learning, compared with evolution

## Development

Requires Python 3.11+, Node 22+ and pnpm.

```sh
# Training
cd training
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
ruff check . && ruff format --check . && pytest
aquarium train runs/minnow       # evolve minnows for 200 generations
aquarium evaluate runs/minnow    # compare them with baselines on unseen tanks

# Viewer
cd web
pnpm install
pnpm dev
pnpm format:check && pnpm typecheck && pnpm test && pnpm build
```

## License

[MIT](LICENSE)
