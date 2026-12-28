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

## Second ecosystem run

**Changes:** food appears at a random height instead of the surface, fish that starve
sink and become food for catfish, there are 3 barracudas per tank instead of 2 (60
instead of 40 in the population), and the confusion effect is stronger: neighbours count
within 60 units instead of 40, with a factor of 1.5 instead of 0.5.

| | First run | Second run |
| --- | ---: | ---: |
| Minnow meals | 10.74 | 6.09 |
| Minnows alive, on average | 41% | 25% |
| Barracuda catches | 2.09 | 3.00 |
| Catfish meals | 1.57 | 4.91 |
| Catfish alive, on average | 57% | 89% |
| Pellets on the floor | 3.5 | 10.6 |
| Minnow neighbours within 40 units | 0.04 | 0.01 |

Every species still beats random brains: minnows 6.09 against 0.48, barracudas 3.00
against 0.63, catfish 4.91 against 0.81.

Catfish now thrive, and barracudas win the arms race: the minnows' training score fell
from about 9 at generation 40 to 6.5 at generation 200.

**Still no schooling.** A likely reason is the fitness score, meals + fraction of time
alive. Surviving is worth at most 1 point against about 6 for meals, while grouping
means sharing food, so eating alone pays more even with strong protection.

## Survival weight

**Change:** minnow fitness counts survival five times: meals + 5 × fraction of time
alive. The other species keep meals + survival.

| | Second run | Survival worth 5 |
| --- | ---: | ---: |
| Minnow meals | 6.09 | 9.60 |
| Minnows alive, on average | 25% | 41% |
| Barracuda catches | 3.00 | 2.24 |
| Barracudas alive, on average | 77% | 38% |
| Catfish meals | 4.91 | 3.07 |
| Minnow neighbours within 40 units | 0.01 | 0.02 |

Minnows learned to eat more and survive longer, which balances the arms race again.
Catfish eat less because fewer minnows starve and become carcasses.

**Still no schooling.** The minnows learned to escape alone rather than together. Either
grouping does not pay off under these rules, or it does but evolution cannot find it,
because moving towards other minnows only helps once they group too.

**Next:** test a hand-written schooling minnow against the evolved barracudas, to tell
those two apart.

## Does schooling pay off?

To tell whether schooling does not pay off or evolution cannot find it, minnows were
given scripted behaviour and tested against the evolved barracudas and catfish of the
survival weight run, in 100 unseen tanks.

**Steering towards other minnows**, added to the evolved minnows' own steering, never
formed real groups: at most 0.2 neighbours on average. Attacks did fail more often, 79%
success instead of 96%, but grouping cost food and survival fell.

**A flaw in the rules:** a barracuda attacked every minnow it touched in the same step.
In one test there were more catches than attacks. This punished exactly the tight groups
that the confusion effect is meant to protect. Each barracuda now attacks at most one
minnow per step.

**A tight scripted school**, with each minnow swimming straight to the middle of the
group, under the rule changes below, except that tanks still had 40 pellets:

| Minnows | Confusion effect | Neighbours | Attacks | Catch rate | Time alive |
| --- | --- | ---: | ---: | ---: | ---: |
| Alone | on | 0.5 | 742 | 96% | 31% |
| Tight school | on | 2.8 | 941 | 56% | 36% |
| Tight school | off | 1.9 | 815 | 100% | 25% |

A tight school now protects minnows, and the protection comes entirely from the
confusion effect. A school is also easier to find, so the gain is moderate.

**Rule changes** made alongside, to favour calm groups:

- Barracudas store up to 3 energy instead of 1.
- Pellets hold random energy, from 0.25 to 5 with higher values exponentially rarer,
  2.0 on average. Fish touching a pellet share it, and there are 20 pellets instead of
  40 to limit the extra food.
- Minnows pay 40% less energy at rest and 20% more at full speed.
- Minnows are scored on survival alone. With plentiful food, the meals count mostly
  measured how much energy a minnow burned, which rewarded swimming fast.

## Third ecosystem run

**Setup:** the rule changes above: one attack per barracuda per step, barracudas store 3
energy, 20 pellets with shareable random energy, cheaper resting for minnows, and
minnows scored on survival alone.

| Species | Evolved | Random brains |
| --- | ---: | ---: |
| Minnows, time alive | 39% | 16% |
| Barracudas, minnows caught | 2.75 | 0.17 |
| Catfish, meals | 2.77 | 0.37 |

Every species learned. Barracudas improved fast at first and the minnows' average score
fell from 2.3 to 1.5 by generation 40, then the minnows slowly recovered to 1.95 and were
still improving at generation 200.

**Still no schooling:** 0.03 neighbours on average, the same as random minnows. Evolved
minnows escaping alone stay alive 39% of the time, more than the scripted tight school
(36%), which did not dodge. Solo escape is a strong strategy that evolution finds first,
and moving towards other minnows only pays once they move towards you too.

**Conclusion for now:** under these rules, schooling would help but does not evolve.
Rule changes to promote it are left for a later milestone.

## Level catfish

**Problem:** in the viewer, catfish climbed the side walls and spent much of their time
on the floor facing straight down, pushing into it. Fish could point in any direction,
and walls let them slide along.

**Change:** catfish tilt at most 20° up or down. Turning past the limit turns them
around instead, so the brain keeps its single turn output.

| Catfish, share of time | Before | After retraining |
| --- | ---: | ---: |
| At a side wall | 6.4% | 0.9% |
| On the floor facing down | 38.4% | 0.0% |
| Pointing steeply up or down | 65.5% | 0.0% |

| Species | Evolved | Random brains | Previous run |
| --- | ---: | ---: | ---: |
| Minnows, time alive | 41% | 15% | 39% |
| Barracudas, minnows caught | 2.68 | 0.35 | 2.75 |
| Catfish, meals | 0.92 | 0.13 | 2.77 |
| Catfish, time alive | 93% | 96% | 66% |

**Why catfish eat less now:** catfish burn very little energy, and a nearly full fish
can only eat what it has burned. Pushing into the floor at full thrust burned energy
without moving, which made room for more meals, so the old score rewarded it. Without
it, catfish rest and eat what they need. This is the same flaw that led to scoring
minnows on survival alone.

## Height and tilt costs

**Problem:** with the tilt limit, catfish stayed at the height they spawned at and
barely moved sideways.

**Change:** the tilt limit is gone. Instead, catfish pay extra energy for swimming
high, $0.06 \cdot height^2$ per second (0 on the floor, 1 at the top), and for
pointing up or down, $0.03 \cdot \sin^2(heading)$. Pellets also sink twice as fast
(30 instead of 15), so more of them reach the floor.

Scored on meals and survival, catfish went back to pushing into the floor, facing
down about half the time: the meals score still rewarded burning energy. Scored on
survival alone, they pushed less, but most never learned to dive:

| Catfish | Meals and survival | Survival alone |
| --- | ---: | ---: |
| Near the floor | – | 26% |
| On the floor facing down | 50% | 16% |
| Time alive | – | 41% (random brains: 35%) |

Faster pellets also cut minnows to 22% time alive.

**Scripted catfish** against the same opponents show what was possible:

| Scripted catfish | Time alive |
| --- | ---: |
| Rest where they spawn | 36% |
| Dive, then rest | 76% |
| Dive, then forage along the floor | 83% |

## Senses for depth and direction

**Problem:** diving pays off, but catfish only see walls within 90 units. In
mid-water nothing in their inputs told them how high they were.

**First attempt, a depth sense:** a new input gives the height above the floor.
Pellets also got their own sinking speeds, from 15 to 30, averaging 25.

| Species | Evolved | Random brains |
| --- | ---: | ---: |
| Minnows, time alive | 29% | 14% |
| Barracudas, minnows caught | 2.98 | 0.58 |
| Catfish, time alive | 41% | 34% |

Minnows recovered thanks to the slower pellets, but catfish did not improve: their
training score barely moved in 200 generations. Every input is measured from the
fish's own point of view, so **no fish knew which way it was facing**. Depth says
how high a catfish is, not which way to turn to go lower, and a brain without
memory cannot work that out from depth changing over time.

**Second attempt, a sense of down:** two more inputs give the sine and cosine of
the heading, so a fish knows which way down is from any direction. Brains now have
23 inputs.

| Species | Evolved | Random brains | Depth sense only |
| --- | ---: | ---: | ---: |
| Minnows, time alive | 27% | 15% | 29% |
| Barracudas, minnows caught | 2.90 | 1.07 | 2.98 |
| Catfish, time alive | **82%** | 38% | 41% |
| Catfish, meals | **7.93** | 0.79 | 2.32 |

| Catfish, share of time | Sense of down | Depth sense only |
| --- | ---: | ---: |
| Near the floor | 81% | 46% |
| On the floor facing down | 32% | 36% |
| Sideways speed, of 60 | 28 | 12 |

Catfish now dive early and forage along the floor, as well as the best scripted
catfish. Minnows also kept closer together than in any earlier run, with 0.53
neighbours on average against at most 0.13 before.

**Still open:** on the floor, catfish often point 45° to 90° down at full thrust
and slide along it. The best catfish already survive every tank, so the extra
energy this costs never lowers their score. See the [to-do list](todo.md).

## Copying the champions with backpropagation

**Question:** can a network trained by gradients learn what evolution found?

**Method:** 20 tanks were filled with copies of the best generation-200 fish of
each species, recording every living fish's 23 senses and 2 actions for 1,500
steps. That gave about 70,000 to 79,000 moments per species. One student per
species, with the same 23-12-2 shape and random starting weights, then learned to
give the same actions. Backpropagation is written by hand in NumPy, and its
gradients are checked against nudging each of the 314 weights.

Two of the 20 tanks were held back to test the students. The first run held back
random moments instead, but neighbouring moments are nearly identical, so that
test was too easy.

```sh
aquarium imitate runs/ecosystem-v8 runs/imitation-v2 --epochs 150
```

Mean squared error on the held-back tanks:

| Student | Epoch 1 | Epoch 30 | Epoch 150 |
| --- | ---: | ---: | ---: |
| Minnow | 0.162 | 0.027 | 0.00002 |
| Barracuda | 0.058 | 0.004 | 0.0018 |
| Catfish | 0.066 | 0.004 | 0.0021 |

Each student then replaced its species in the tank, with teachers playing the other
two. Averages over 8 sets of 100 new tanks, with the standard error of the
difference in meals:

| Species | Teacher | Student | Difference in meals |
| --- | ---: | ---: | ---: |
| Minnow, meals (time alive) | 0.89 (28.6%) | 0.92 (28.7%) | +0.02 ± 0.01 |
| Barracuda, meals (time alive) | 2.19 (77.0%) | 2.21 (77.3%) | +0.03 ± 0.04 |
| Catfish, meals (time alive) | 9.10 (82.4%) | 9.16 (82.6%) | +0.06 ± 0.04 |

**Result:** the students play as well as their teachers. One set of 100 tanks is
too few to compare them: a single set had the minnow student 0.10 meals behind.

The minnow student recovered its teacher's weights. All 12 hidden neurons match one
of the teacher's to within about 1%, in a different order and some with every sign
flipped, which leaves the behaviour unchanged. The barracuda and catfish students
behave like their teachers with different weights.

The whole run took 38 seconds, but this is not a race against evolution: the
students were shown the answers that evolution had to discover. Copying also cannot
beat the teacher, which is why reinforcement learning comes next.
