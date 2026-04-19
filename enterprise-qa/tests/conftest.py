from __future__ import annotations

import sys
from pathlib import Path

import pytest


SKILL_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = SKILL_ROOT.parents[2]

if str(SKILL_ROOT) not in sys.path:
    sys.path.insert(0, str(SKILL_ROOT))

if str(WORKSPACE_ROOT) not in sys.path:
    sys.path.insert(0, str(WORKSPACE_ROOT))


@pytest.fixture(scope="session")
def config_path() -> Path:
    return SKILL_ROOT / "config.yaml.example"


@pytest.fixture(scope="session")
def app(config_path):
    from src.main import EnterpriseQASkill

    return EnterpriseQASkill(config_path)
