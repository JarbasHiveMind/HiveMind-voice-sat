"""The satellite must not install a hivemind-ggwave that leaks the pairing."""
import tomllib
from pathlib import Path

import pytest
from packaging.requirements import Requirement

# without ggwave-cli, these send the access key to a public web service
LEAKING = ["0.0.1", "0.0.4a1", "0.0.5a1", "0.0.5a2"]


@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="HiveMind-voice-sat#113")
def test_no_ggwave_release_that_leaks_the_pairing_is_accepted():
    pyproject = Path(__file__).parents[1] / "pyproject.toml"
    project = tomllib.loads(pyproject.read_text())["project"]
    ggwave = next(r for r in map(Requirement, project["dependencies"])
                  if r.name == "hivemind-ggwave")
    assert list(ggwave.specifier.filter(LEAKING, prereleases=True)) == []
