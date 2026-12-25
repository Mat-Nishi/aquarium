import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from aquarium.coevolution import CoevolutionRun, coevolve
from aquarium.config import load_ecosystem_rules, load_species, load_world_config
from aquarium.ecosystem_evaluation import ecosystem_champions, run_counts, swap_tests
from aquarium.evaluation import champions, compare, latest_checkpoint
from aquarium.evolution import Trials
from aquarium.export import export_ecosystem, export_model, is_ecosystem_run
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

    export_parser = commands.add_parser("export", help="save champions for the web viewer")
    export_parser.add_argument("folder", type=Path)
    export_parser.add_argument("destination", type=Path)
    export_parser.add_argument(
        "--generations", type=int, nargs="+", default=[0, 10, 20, 50, 100, 200]
    )
    export_parser.add_argument("--fish", type=int, default=20)

    coevolve_parser = commands.add_parser("coevolve", help="evolve every species together")
    coevolve_parser.add_argument("folder", type=Path)
    coevolve_parser.add_argument("--generations", type=int, default=CoevolutionRun.generations)
    coevolve_parser.add_argument("--seed", type=int, default=CoevolutionRun.seed)
    coevolve_parser.add_argument("--workers", type=int, default=4)

    ecosystem_parser = commands.add_parser(
        "evaluate-ecosystem", help="test each evolved species against random brains"
    )
    ecosystem_parser.add_argument("folder", type=Path)
    ecosystem_parser.add_argument("--tanks", type=int, default=100)
    ecosystem_parser.add_argument("--seed", type=int, default=1_000_000)

    args = parser.parse_args()
    commands_by_name = {
        "train": run_training,
        "evaluate": run_evaluation,
        "export": run_export,
        "coevolve": run_coevolution,
        "evaluate-ecosystem": run_ecosystem_evaluation,
    }
    commands_by_name[args.command](args)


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


def run_export(args: argparse.Namespace) -> None:
    if is_ecosystem_run(args.folder):
        export_ecosystem(args.folder, args.destination, args.generations)
    else:
        export_model(args.folder, args.destination, args.generations, args.fish)
    size = args.destination.stat().st_size / 1024
    print(f"wrote {args.destination} ({size:.0f} KiB)")


def run_coevolution(args: argparse.Namespace) -> None:
    run = CoevolutionRun(generations=args.generations, seed=args.seed)
    with ProcessPoolExecutor(args.workers) as executor:
        coevolve(
            run,
            load_species(),
            load_world_config(),
            load_ecosystem_rules(),
            args.folder,
            executor,
            print_species,
        )


def print_species(number: int, fitness: dict, seconds: float) -> None:
    scores = "  ".join(f"{name} {values.mean():5.2f}" for name, values in fitness.items())
    print(f"generation {number:>4}  {scores}  {seconds:5.1f}s", flush=True)


def run_ecosystem_evaluation(args: argparse.Namespace) -> None:
    checkpoint = latest_checkpoint(args.folder)
    evolved = ecosystem_champions(checkpoint, run_counts(args.folder))
    reports = swap_tests(
        evolved,
        load_species(),
        load_world_config(),
        load_ecosystem_rules(),
        args.tanks,
        Trials().steps,
        args.seed,
    )

    print(f"{checkpoint.name}, {args.tanks} unseen tanks\n")
    names = list(evolved)
    print(
        f"{'line-up':<18}"
        + "".join(f"{name + ' meals':>17}" for name in names)
        + f"{'neighbours':>12}{'fallen food':>13}{'minnow depth':>14}"
    )
    for label, report in reports.items():
        cells = "".join(f"{report.meals[n]:>9.2f} ({report.survival[n]:>4.0%})" for n in names)
        print(
            f"{label:<18}{cells}{report.neighbours:>12.2f}{report.fallen_food:>13.1f}"
            f"{report.minnow_depth:>14.0f}"
        )
