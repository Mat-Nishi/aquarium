import json

import pytest

from aquarium.golden import GOLDEN_DIR, make_golden


@pytest.mark.parametrize("name, case", make_golden().items())
def test_golden_cases_are_up_to_date(name, case):
    saved = json.loads((GOLDEN_DIR / f"{name}.json").read_text())

    assert saved == json.loads(json.dumps(case)), (
        f"shared/golden/{name}.json is out of date: run python scripts/make_golden.py"
    )
