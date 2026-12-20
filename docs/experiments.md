# Experiments

Results from the project, including the ones that did not work out.

## Simulation speed

**Question:** is a NumPy simulation fast enough to evolve fish on a laptop-class CPU?

Ten minnows with random brains and 40 food pellets per tank, on one core:

| Tanks at once | Fish-steps per second |
| ---: | ---: |
| 1 | 80,000 |
| 10 | 306,000 |
| 50 | 396,000 |
| 200 | 405,000 |

Simulating tanks together is about five times faster than one at a time, and the
gain levels off at around 50 tanks. Sensing takes about 70% of the time, and the
neural network only 4%.

Splitting 200 tanks of 1,500 steps across processes scales almost linearly:

| Processes | Time |
| ---: | ---: |
| 1 | 8.3 s |
| 2 | 4.3 s |
| 4 | 2.3 s |

**Conclusion:** yes. At four processes, 200 generations of this size take about
8 minutes of simulation, so no further optimisation is needed yet.

Reproduce the first table with `python scripts/benchmark.py` in `training/`.
