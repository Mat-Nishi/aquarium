# Neural Aquarium

A simulated aquarium where every fish is steered by its own small neural network.
No behaviour is scripted: species differ only in their bodies, senses and diets,
and evolution has to work out the rest.

**[Try the live demo](https://aquarium.nishisys.dev)**

![Minnows, barracudas and catfish swimming in the simulated tank](docs/media/tank.webp)

## The tank

| Species | Eats | Body and senses |
| --- | --- | --- |
| Minnow | Sinking pellets | Small and agile, wide but short vision |
| Barracuda | Minnows | Fast with wide turns, narrow but long vision |
| Catfish | Food and carcasses on the floor | Slow and cheap to run, short all-round vision |

Every species evolves its own population, scored against the others. Evolved fish
of every species clearly beat random brains. Catfish learned to dive early and
forage along the floor once they could sense their depth and which way is down.
A minnow in a group is harder for a barracuda to catch, and a scripted school does
survive better, but schooling has not evolved yet. The
[experiment log](docs/experiments.md) covers each run, including the ones that
failed.

## Inside a brain

Click or tap any fish in the demo to watch its network make decisions. The tank
shows what it can see, and a panel shows its 23 senses, 12 hidden neurons and 2
actions (turn and thrust) firing live.

![The brain inspector following a barracuda](docs/media/inspector.webp)

## How it works

Fish are trained in Python, then their network weights are exported to a browser
viewer that runs the simulation live. Both sides read the same constants from
`shared/`.

| Folder | Contents |
| --- | --- |
| `shared/` | Constants used by both the trainer and the viewer |
| `training/` | Python simulation and evolution |
| `web/` | TypeScript viewer |
| `docs/` | [Experiment results](docs/experiments.md) and the [to-do list](docs/todo.md) |

## Roadmap

- [x] Neural network written from scratch in NumPy
- [x] Tank physics and fish senses
- [x] Minnows that evolve to find food
- [x] Live browser demo
- [x] Predators and bottom feeders that evolve together
- [x] Brain inspector and generation slider
- [x] Hand-written backpropagation that copies the evolved champions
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
aquarium coevolve runs/ecosystem            # evolve all three species together
aquarium evaluate-ecosystem runs/ecosystem  # test each species against random brains
aquarium export runs/ecosystem ../web/public/models/ecosystem.json

# Viewer
cd web
pnpm install
pnpm dev
pnpm format:check && pnpm typecheck && pnpm test && pnpm build
```

## License

[MIT](LICENSE)
