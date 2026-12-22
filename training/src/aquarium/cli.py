import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from aquarium.config import load_species, load_world_config
from aquarium.evaluation import champions, compare, latest_checkpoint
from aquarium.evolution import Trials
from aquarium.training import Generation, Run, train


def main() -> None:
    parser = argparse.ArgumentParser(prog="aquarium")
    commands = parser.add_subparsers(dest="command", required=True)

    train_parser = commands.add_parser("train", help="evolve a population of fish")
    train_parser.add_argument("folder", type=Path)
    train_parser.add_argument("--species", default=Run.species)
    train_parser.add_argument("--generations", type=int, default=Run.generations)
    train_parser.add_argument("--population", type=int, default=Run.population)
    train_parser.add_argument("--seed", type=int, default=Run.seed)
    train_parser.add_argument("--workers", type=int, default=4)

    evaluate_parser = commands.add_parser("evaluate", help="compare a run with baselines")
    evaluate_parser.add_argument("folder", type=Path)
    evaluate_parser.add_argument("--tanks", type=int, default=200)
    evaluate_parser.add_argument("--seed", type=int, default=1_000_000)

    args = parser.parse_args()
    if args.command == "train":
        run_training(args)
    else:
        run_evaluation(args)


def run_training(args: argparse.Namespace) -> None:
    run = Run(
        species=args.species,
        generations=args.generations,
        population=args.population,
        seed=args.seed,
    )
    species = load_species()[run.species]
    with ProcessPoolExecutor(args.workers) as executor:
        train(run, species, load_world_config(), args.folder, executor, print_generation)


def print_generation(generation: Generation) -> None:
    print(
        f"generation {generation.number:>4}  mean {generation.mean:6.2f}  "
        f"best {generation.best:6.2f}  {generation.seconds:5.1f}s",
        flush=True,
    )


def run_evaluation(args: argparse.Namespace) -> None:
    checkpoint = latest_checkpoint(args.folder)
    trials = Trials()
    evolved = champions(checkpoint, trials.fish_per_tank)
    run = json.loads((args.folder / "run.json").read_text())
    species = load_species()[run["species"]]
    results = compare(evolved, species, load_world_config(), args.tanks, trials.steps, args.seed)

    print(f"{checkpoint.name}, {args.tanks} unseen tanks of {trials.fish_per_tank} fish\n")
    print(f"{'team':<12} {'meals per fish':>16} {'time alive':>11}")
    for name, result in results.items():
        meals = f"{result.meals:.2f} ± {result.meals_error:.2f}"
        print(f"{name:<12} {meals:>16} {result.survival:>11.0%}")
