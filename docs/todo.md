# To do

Behaviours to address later. Measurements are from the current model on 100
unseen tanks.

## Minnow schooling

Minnows in a group are harder to catch, and a scripted tight school survives
better (36% against 31% time alive), but schooling has never evolved. The current
minnows average 0.53 neighbours within 40 units, the most of any run so far, but
far from a school.

## Catfish pushing into the floor

Half of the catfish's time on the floor is spent pointing 45° to 90° down at full
thrust, sliding sideways along it. Facing down costs energy, but the best catfish
survive every tank anyway, so their survival score cannot tell the difference.
Ideas:

- also score catfish on the energy they keep, so wasting it lowers their score;
- make the floor push back, so pushing into it slows a fish down instead of
  letting it slide;
- draw catfish level while they rest on the floor.

## Barracuda isolation

Barracudas hunt alone: each keeps about 385 units from the nearest other
barracuda and cruises at close to top speed. They never work together, for
example to herd a group of minnows.
