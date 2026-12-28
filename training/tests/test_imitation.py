import json
import sys

import numpy as np
import pytest

from aquarium import cli
from aquarium.brain import BrainShape, forward, random_genomes
from aquarium.config import load_ecosystem_rules, load_species, load_world_config
from aquarium.imitation import (
    Course,
    Lessons,
    champion_teams,
    compare_students,
    imitate,
    record,
    split_by_tank,
)
from aquarium.simulation import FISH_BRAIN

WORLD = load_world_config()
SPECIES = load_species()
RULES = load_ecosystem_rules()
COUNTS = {"minnow": 4, "barracuda": 1, "catfish": 2}


def champions(seed=0):
    rng = np.random.default_rng(seed)
    return {name: random_genomes(FISH_BRAIN, (count + 2,), rng) for name, count in COUNTS.items()}


def test_champion_teams_fill_the_tank_with_copies_of_the_best():
    best = champions()

    teams = champion_teams(best, COUNTS)

    assert teams["minnow"].shape == (4, FISH_BRAIN.genome_size)
    np.testing.assert_array_equal(teams["minnow"], np.repeat(best["minnow"][:1], 4, axis=0))


def test_recording_pairs_each_moment_with_the_teachers_answer():
    teams = champion_teams(champions(), COUNTS)

    lessons = record(teams, FISH_BRAIN, SPECIES, WORLD, RULES, tanks=2, steps=6, seed=3)

    assert set(lessons) == set(COUNTS)
    for name, lesson in lessons.items():
        assert 0 < len(lesson.inputs) <= 2 * 6 * COUNTS[name]
        assert lesson.inputs.shape[1] == FISH_BRAIN.inputs
        assert lesson.tanks.shape == (len(lesson.inputs),)
        assert set(lesson.tanks) == {0, 1}
        np.testing.assert_allclose(
            lesson.targets, forward(FISH_BRAIN, teams[name][0], lesson.inputs)
        )


def test_held_out_tanks_share_no_moments_with_training():
    tanks = np.tile(np.arange(20), 7)

    train, held = split_by_tank(tanks, 0.1, np.random.default_rng(0))

    assert len(set(tanks[held])) == 2
    assert set(tanks[train]).isdisjoint(tanks[held])
    assert sorted([*train, *held]) == list(range(len(tanks)))


def test_holding_back_a_tank_needs_more_than_one():
    with pytest.raises(ValueError, match="at least two"):
        split_by_tank(np.zeros(5, dtype=int), 0.1, np.random.default_rng(0))


def test_student_learns_to_copy_a_teacher_it_has_never_seen():
    shape = BrainShape(inputs=5, hidden=6, outputs=2)
    rng = np.random.default_rng(4)
    teacher = random_genomes(shape, (), rng) * 2
    inputs = rng.uniform(-1, 1, size=(3000, shape.inputs))
    lessons = Lessons(inputs, forward(shape, teacher, inputs), np.arange(3000) % 10)

    _, history = imitate(lessons, shape, Course(epochs=40, batch=64, learning_rate=0.01))

    assert len(history) == 40
    assert history[-1].held_out_error < 0.02 * lessons.targets.var()


def test_students_are_compared_one_species_at_a_time():
    teams = champion_teams(champions(), COUNTS)
    students = {name: team[0] for name, team in teams.items()}

    reports = compare_students(teams, students, SPECIES, WORLD, RULES, tanks=2, steps=10, seed=5)

    assert list(reports) == ["teachers", "student minnow", "student barracuda", "student catfish"]


def test_imitate_command_records_trains_and_saves_students(tmp_path, monkeypatch, capsys):
    run = tmp_path / "run"
    run.mkdir()
    (run / "run.json").write_text(json.dumps({"ecosystem": {"counts": COUNTS}}))
    best = champions()
    np.savez(
        run / "generation_0200.npz",
        **{f"{name}_population": genomes for name, genomes in best.items()},
        **{f"{name}_fitness": np.arange(len(genomes), 0, -1.0) for name, genomes in best.items()},
    )
    out = tmp_path / "students"
    argv = ["aquarium", "imitate", str(run), str(out), "--tanks", "2", "--steps", "8"]
    monkeypatch.setattr(sys, "argv", [*argv, "--epochs", "2", "--compare-tanks", "2"])

    cli.main()

    saved = np.load(out / "students.npz")
    assert set(saved.files) == set(COUNTS)
    assert saved["minnow"].shape == (FISH_BRAIN.genome_size,)
    assert (out / "history.csv").read_text().count("\n") == 1 + 2 * len(COUNTS)
    assert "student catfish" in capsys.readouterr().out
