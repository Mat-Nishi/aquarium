# To do

Ideas and known issues to come back to.

## Behaviours

Measurements are from the current model on 100 unseen tanks.

### Minnow schooling

Minnows in a group are harder to catch, and a scripted tight school survives
better (36% against 31% time alive), but schooling has never evolved. The current
minnows average 0.53 neighbours within 40 units, the most of any run so far, but
far from a school.

### Catfish pushing into the floor

Half of the catfish's time on the floor is spent pointing 45° to 90° down at full
thrust, sliding sideways along it. Facing down costs energy, but the best catfish
survive every tank anyway, so their survival score cannot tell the difference.
Ideas:

- also score catfish on the energy they keep, so wasting it lowers their score;
- make the floor push back, so pushing into it slows a fish down instead of
  letting it slide;
- draw catfish level while they rest on the floor.

### Barracuda isolation

Barracudas hunt alone: each keeps about 385 units from the nearest other
barracuda and cruises at close to top speed. They never work together, for
example to herd a group of minnows.

## Simulation

### Reproduction instead of respawning

A fish that dies is replaced 3 seconds later by a new fish with one of the
champions' brains. Instead, fish that eat well could reproduce, passing a mutated
copy of their brain to their young, so evolution keeps going live in the tank.

### Objects to hide behind

Rocks, caves and plants that fish cannot swim through, both as decoration and as
places for prey to hide or to break a predator's chase. Fish would need a sense
for obstacles.

### More species

New bodies, diets and roles, each with its own evolving population.

### More realistic movement

Fish steer with two outputs, turn and thrust, so they can spin on the spot and
change direction instantly. Turning could depend on speed, carry some momentum,
or come from a burst-and-glide tail stroke.

## Learning

### Backpropagation

Hand-written backpropagation can already copy the evolved champions (see the
[experiments](experiments.md)). Next, train brains without a teacher, in PyTorch
with reinforcement learning (REINFORCE, then PPO), and compare the results with
evolution.

## Viewer

### Interface polish

Further improvements to the page and controls.

### Softer light rays

Light rays end in a visible edge. They should fade out smoothly instead.
