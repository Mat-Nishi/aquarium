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

## First full minnow run

**Setup:** 200 minnows, 200 generations, eight trials per fish, seed 0. The run took
about 8 minutes on four cores.

| Generation | Average fitness | Best fitness |
| ---: | ---: | ---: |
| 0 | 3.2 | 12.4 |
| 25 | 15.4 | 32.1 |
| 50 | 17.8 | 35.3 |
| 100 | 17.9 | 38.1 |
| 200 | 18.0 | 36.0 |

Almost all the progress happened in the first 50 generations.

**Evaluation:** the 10 fittest fish of the last generation, against random brains and
a hand-written food chaser, in 200 tanks never used in training:

| Team | Meals per fish | Time alive |
| --- | ---: | ---: |
| Random brains | 2.52 ± 0.06 | 62% |
| Food chaser | 7.94 ± 0.16 | 71% |
| Evolved | 18.53 ± 0.21 | 61% |

A second set of 200 unseen tanks gave 2.63, 8.08 and 18.59.

**Conclusion:** evolved minnows eat 7.4 times as much as random ones and 2.3 times as
much as the hand-written chaser. They swim at nearly full speed all the time, which
costs a lot of energy, so they spend slightly less time alive than the chaser does.

**Checking for loopholes:** evolved fish take 43% of their meals in the top 5% of the
tank, where food arrives, against 11% for the chaser. But 28% of their meals are
pellets that have been sinking for over 10 seconds, so they hunt at every depth
rather than only waiting at the surface.

## First ecosystem run

**Setup:** 10 minnows, 2 barracudas and 3 catfish per tank. Each species has its own
population (200, 40 and 60) and all three evolve together for 200 generations, seed 0.
Minnows eat sinking food, catfish eat food on the floor and barracudas eat minnows. A
minnow with neighbours within 40 units is harder to catch: the chance is
1 / (1 + 0.5 × neighbours).

**Did each species learn?** The champions of the last generation in 100 unseen tanks,
replacing one species at a time with random brains (`aquarium evaluate-ecosystem`):

| Species | Evolved | Random brains |
| --- | ---: | ---: |
| Minnow, meals | 10.74 | 0.61 |
| Barracuda, minnows caught | 2.09 | 0.88 |
| Catfish, meals | 1.57 | 0.18 |

All three learned, minnows most and barracudas least.

**Arms race or cycling?** Minnows caught per barracuda, pitting barracudas from one
generation against minnows from another (measured with a one-off script):

| Barracudas \ Minnows | 20 | 50 | 100 | 150 | 200 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20 | 2.58 | 2.38 | 1.64 | 1.54 | 1.73 |
| 50 | 3.13 | 2.73 | 2.30 | 1.88 | 1.69 |
| 100 | 3.33 | 2.74 | 2.73 | 2.08 | 1.85 |
| 150 | 3.56 | 3.12 | 3.20 | 2.62 | 2.09 |
| 200 | 3.36 | 3.24 | 3.10 | 2.48 | 2.10 |

Later barracudas catch more minnows of every generation, and later minnows are harder
to catch for barracudas of every generation. This is an arms race rather than a cycle,
so opponents from past generations were not needed. It also explains why the
barracudas' training score fell late in the run.

**Food on the floor:** evolved minnows catch most food before it lands. An average of
3.5 pellets rest on the floor with evolved minnows, against 9.4 with random ones.
Evolved minnows stay in the upper third of the tank.

**No schooling:** evolved minnows average 0.04 neighbours within 40 units, about the
same as random minnows. With two barracudas per tank, the confusion effect seems too
weak to make grouping worth it.

**Next:** food appearing anywhere in the tank, carcasses that feed the catfish, a third
barracuda and a stronger confusion effect.
