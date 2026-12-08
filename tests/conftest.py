"""Pytest setup for the faithcheckai suite.

Installed artifact verification gate: when the environment variable
``FAITHCHECKAI_INSTALLED_CHECK`` is set to ``"1"``, pytest asserts at
session start that the imported ``faithcheckai`` package resolves
inside site-packages, i.e. that the suite is exercising an
installed artifact, not the source tree, and prints the resolved
path. The validation runs for the built artifacts set the variable
and run a copied ``tests/`` tree from outside the source tree (see
VALIDATION.md). With the variable unset, this module changes
nothing about the run.
"""
from __future__ import annotations

import os
from pathlib import Path


def pytest_sessionstart(session):
    if os.environ.get("FAITHCHECKAI_INSTALLED_CHECK") != "1":
        return
    import faithcheckai

    path = Path(faithcheckai.__file__).resolve()
    assert "site-packages" in path.parts, (
        "FAITHCHECKAI_INSTALLED_CHECK=1 but faithcheckai resolved to "
        f"{path}, which is not inside site-packages"
    )
    print(f"FAITHCHECKAI_INSTALLED_CHECK: faithcheckai imported from {path}")
