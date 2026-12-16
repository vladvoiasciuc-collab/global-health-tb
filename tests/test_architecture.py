"""Architecture test: each app layer may only depend on the layers below it.

The production layout is flat files and packages under app/:

    domain.py              – value objects, no I/O
    repositories/          – SQLAlchemy / models only
    services/              – business rules, no HTTP
    controllers/           – HTTP / HTML, no SQL
    dependencies.py        – composition root (may wire any layer)
    main.py                – application entry point

The rules below are checked by parsing imports with ast, so a forbidden
dependency cannot hide behind a late (function-level) import.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

APP_ROOT = Path(__file__).resolve().parents[1] / "app"


def _python_files(*relative: str) -> list[Path]:
    paths: list[Path] = []
    for rel in relative:
        path = APP_ROOT / rel
        if path.is_file():
            paths.append(path)
        elif path.is_dir():
            paths.extend(sorted(path.glob("*.py")))
        else:
            raise FileNotFoundError(f"missing layer path: {path}")
    return paths


def imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
    return found


def _violations(paths: list[Path], forbidden_prefixes: tuple[str, ...]) -> list[str]:
    problems: list[str] = []
    for path in paths:
        for module in sorted(imported_modules(path)):
            for prefix in forbidden_prefixes:
                if module == prefix or module.startswith(prefix + "."):
                    rel = path.relative_to(APP_ROOT.parent)
                    problems.append(f"{rel} imports {module}")
    return problems


def test_domain_imports_nothing_from_other_app_layers_or_frameworks():
    problems = _violations(
        _python_files("domain.py"),
        (
            "app.repositories",
            "app.services",
            "app.controllers",
            "app.dependencies",
            "app.main",
            "app.models",
            "app.database",
            "fastapi",
            "sqlalchemy",
        ),
    )
    assert problems == []


def test_repository_must_not_import_controllers_or_service():
    problems = _violations(
        _python_files("repositories"),
        (
            "app.controllers",
            "app.services",
            "app.dependencies",
            "app.main",
            "fastapi",
        ),
    )
    assert problems == []


def test_service_must_not_import_controllers_or_fastapi():
    problems = _violations(
        _python_files("services"),
        (
            "app.controllers",
            "app.dependencies",
            "app.main",
            "app.models",
            "app.database",
            "fastapi",
            "sqlalchemy",
        ),
    )
    assert problems == []


def test_controllers_must_not_import_repository_or_sqlalchemy():
    problems = _violations(
        _python_files("controllers"),
        (
            "app.repositories",
            "app.models",
            "app.database",
            "sqlalchemy",
        ),
    )
    assert problems == []


def test_current_layer_imports_match_the_expected_layout():
    """Sanity check that the files we reason about in the lab still exist
    and that the composition root is the only place that wires the repository
    into the service."""
    domain_imports = imported_modules(APP_ROOT / "domain.py")
    assert not any(name.startswith("app.") for name in domain_imports)

    repo_imports = imported_modules(APP_ROOT / "repositories" / "observation_repository.py")
    assert "app.domain" in repo_imports
    assert "app.models" in repo_imports

    service_imports = imported_modules(APP_ROOT / "services" / "observation_service.py")
    assert "app.domain" in service_imports
    assert "app.repositories.observation_repository" in service_imports

    controller_imports = imported_modules(APP_ROOT / "controllers" / "observation_controller.py")
    assert "app.domain" in controller_imports
    assert "app.services.observation_service" in controller_imports
    assert "app.dependencies" in controller_imports

    composition_root = imported_modules(APP_ROOT / "dependencies.py")
    assert "app.repositories.observation_repository" in composition_root
    assert "app.services.observation_service" in composition_root


@pytest.mark.parametrize(
    "relpath",
    [
        "domain.py",
        "repositories/observation_repository.py",
        "services/observation_service.py",
        "controllers/observation_controller.py",
        "controllers/form_fields.py",
        "dependencies.py",
        "main.py",
    ],
)
def test_layered_modules_are_present(relpath: str):
    assert (APP_ROOT / relpath).is_file()
