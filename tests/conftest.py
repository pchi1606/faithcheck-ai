"""Pytest setup for the faithcheck suite.

Installed-artifact verification gate: when the environment variable
``FAITHCHECK_INSTALLED_CHECK`` is set to ``"1"``, pytest asserts at
session start that the imported ``faithcheck`` package resolves
inside site-packages — i.e. that the suite is exercising an
installed artifact, not the source tree — and prints the resolved
path. The validation runs for the built artifacts set the variable
and run a copied ``tests/`` tree from outside the source tree (see
VALIDATION.md). With the variable unset, this module changes
nothing about the run.
"""
from __future__ import annotations

import os
from pathlib import Path


def pytest_sessionstart(session):
    if os.environ.get("FAITHCHECK_INSTALLED_CHECK") != "1":
        return
    import faithcheck

    path = Path(faithcheck.__file__).resolve()
    assert "site-packages" in path.parts, (
        "FAITHCHECK_INSTALLED_CHECK=1 but faithcheck resolved to "
        f"{path}, which is not inside site-packages"
    )
    print(f"FAITHCHECK_INSTALLED_CHECK: faithcheck imported from {path}")
