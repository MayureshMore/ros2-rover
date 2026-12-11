## What

<!-- One or two sentences. -->

## Why

<!-- The problem this solves or the decision it implements. -->

## How tested

<!-- Commands you ran and what they showed (colcon test, pio test, sim run, bench test). -->

## Results

<!-- results/ file paths and commit SHA only. Never type numbers in by hand.
     Unmeasured numbers are TODO(measure). Write "n/a" if this PR has no results. -->

## Screenshots or GIFs

<!-- Anything visual: RViz, Gazebo, plots, wiring photos. -->

## Refs

Refs: #

## Workstream and owner

- Workstream: <!-- networking-ci (MM) / sim-nav (ZP) / hardware-firmware (SP) -->
- Owner: <!-- MM / ZP / SP -->
- Reviewer (not the workstream owner): <!-- @handle -->

## Checklist

- [ ] Every commit is authored by the person who did the work (`git log --format='%an %s'`)
- [ ] Tests and `pre-commit run --all-files` pass locally
- [ ] `CONTRIBUTIONS.md` updated
- [ ] Docs checked: `README.md` and `ARCHITECTURE.md` updated in this PR, or still accurate as they are (the `Docs check` CI job reads this box)
- [ ] No secrets, datasets, videos, rosbags or model weights added
- [ ] Interface changes (topics, frames, `rover_geometry.yaml`, results CSV columns) are also in `docs/interfaces.md`
- [ ] Hardware: no motor commands were sent without the physical owner (SP) confirming the rover was clear and powered correctly
