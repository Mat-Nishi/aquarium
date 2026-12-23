import json
import math

import pytest

from aquarium.golden import GOLDEN_DIR, make_golden


def differences(saved, fresh, path=""):
    if isinstance(fresh, dict):
        if saved.keys() != fresh.keys():
            return [f"{path}: keys differ"]
        return [d for key in fresh for d in differences(saved[key], fresh[key], f"{path}.{key}")]
    if isinstance(fresh, list):
        if len(saved) != len(fresh):
            return [f"{path}: length {len(saved)} != {len(fresh)}"]
        return [
            d
            for i, (a, b) in enumerate(zip(saved, fresh, strict=True))
            for d in differences(a, b, f"{path}[{i}]")
        ]
    if math.isclose(saved, fresh, rel_tol=1e-9, abs_tol=1e-9):
        return []
    return [f"{path}: {saved} != {fresh}"]


@pytest.mark.parametrize("name, case", make_golden().items())
def test_golden_cases_are_up_to_date(name, case):
    saved = json.loads((GOLDEN_DIR / f"{name}.json").read_text())

    found = differences(saved, json.loads(json.dumps(case)))

    assert not found, (
        f"shared/golden/{name}.json is out of date: run python scripts/make_golden.py\n"
        + "\n".join(found[:5])
    )
