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

## A food loophole found by evolution

**What happened:** the first evolved minnows averaged a fitness of 36, although a
fish needs only about 18 meals to sprint for a whole trial.

**Cause:** eaten food reappeared at the surface immediately, so eating there
created more food there. Evolved fish took 55% of their meals in the top tenth of
the tank.

**Fix:** food now takes time to regrow. Average fitness after 30 generations with
different delays, for one seed:

| Regrowth delay | Random fish | Evolved fish |
| ---: | ---: | ---: |
| none | 3.6 | 36.7 |
| 10 s | 3.1 | 15.7 |
| 20 s | 2.8 | 8.9 |
| 40 s | 2.2 | 5.6 |

With 20 seconds or more, fitness nearly stopped improving after 10 generations, so
the delay is 10 seconds. Fish still favour the surface, where food arrives.

## Mutation size

**Question:** how much should each weight change between parent and child?

Average fitness of 200 minnows after 30 generations, with four trials per fish:

| Mutation size | Seed 1 | Seed 2 |
| ---: | ---: | ---: |
| 0.01 | 13.7 | 10.9 |
| 0.03 | 15.9 | 13.7 |
| 0.1 | 15.9 | 15.7 |
| 0.3 | 14.7 | 13.5 |

**Conclusion:** 0.1 did best or tied on both seeds. Two seeds are too few to
separate it reliably from 0.03, but both clearly beat 0.01.
