"""Architecture test: each app layer may only depend on the layers below it.

The production layout is flat files and packages under app/:

    domain.py              – value objects, no I/O
    repositories/          – SQLAlchemy / models only
    services/              – business rules, no HTTP
    controllers/           – HTTP / HTML, no SQL (incl. controllers/api/, the REST API)
    dependencies.py        – composition root (may wire any layer)
    main.py                – application entry point

The rules below are checked by parsing imports with ast, so a forbidden
dependency cannot hide behind a late (function-level) import.

Lab 4 adds the browser code in app/static/js/, organised in layers too:
api-client.js (data access, the only fetch), period-averages-model.js (no DOM,
no fetch), period-averages-view.js (DOM only, never innerHTML) and
period-averages-page.js (controller). Those rules are checked on the source text.

Lab 5 adds app/ml/ (algorithms, pipeline, metrics: scikit-learn, no HTTP, no
SQL) used by the services, and the same three browser layers for the analysis
and the classification pages.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

APP_ROOT = Path(__file__).resolve().parents[1] / "app"
JS_ROOT = APP_ROOT / "static" / "js"


def _python_files(*relative: str) -> list[Path]:
    paths: list[Path] = []
    for rel in relative:
        path = APP_ROOT / rel
        if path.is_file():
            paths.append(path)
        elif path.is_dir():
            # Recursive, so sub-packages such as controllers/api/ are covered too.
            paths.extend(sorted(path.rglob("*.py")))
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
        "controllers/templating.py",
        "controllers/period_average_page_controller.py",
        "controllers/api/__init__.py",
        "controllers/api/schemas.py",
        "controllers/api/reference_data_api.py",
        "controllers/api/period_average_api.py",
        "repositories/period_average_repository.py",
        "services/period_average_service.py",
        "static/js/api-client.js",
        "static/js/period-averages-model.js",
        "static/js/period-averages-view.js",
        "static/js/period-averages-page.js",
        "templates/base.html",
        "templates/period_averages.html",
        "dependencies.py",
        "main.py",
        "errors.py",
        "ml/algorithms.py",
        "ml/metrics.py",
        "repositories/analysis_repository.py",
        "services/analysis_service.py",
        "services/classification_service.py",
        "controllers/analysis_page_controller.py",
        "controllers/classification_page_controller.py",
        "controllers/api/analysis_api.py",
        "controllers/api/ml_api.py",
        "controllers/api/figures.py",
        "controllers/api/errors.py",
        "templates/analysis.html",
        "templates/classification.html",
    ],
)
def test_layered_modules_are_present(relpath: str):
    assert (APP_ROOT / relpath).is_file()


def test_rest_controllers_are_checked_by_the_controller_rule():
    checked = {path.relative_to(APP_ROOT).as_posix() for path in _python_files("controllers")}
    assert "controllers/api/period_average_api.py" in checked
    assert "controllers/api/reference_data_api.py" in checked
    assert "controllers/api/schemas.py" in checked


def test_composition_root_wires_the_period_average_layers():
    composition_root = imported_modules(APP_ROOT / "dependencies.py")
    assert "app.repositories.period_average_repository" in composition_root
    assert "app.services.period_average_service" in composition_root

    service_imports = imported_modules(APP_ROOT / "services" / "period_average_service.py")
    assert "app.repositories.period_average_repository" in service_imports


def test_page_shell_controller_needs_no_service_instance_or_database():
    imports = imported_modules(APP_ROOT / "controllers" / "period_average_page_controller.py")
    assert "app.dependencies" not in imports
    assert not any(name.startswith("app.repositories") for name in imports)


# --- browser code (app/static/js) -----------------------------------------------


def _js(name: str) -> str:
    return (JS_ROOT / name).read_text(encoding="utf-8")


def _js_imports(name: str) -> set[str]:
    return set(re.findall(r'from\s+"(\./[^"]+)"', _js(name)))


def test_only_the_api_client_talks_to_the_network():
    for path in sorted(JS_ROOT.glob("*.js")):
        source = path.read_text(encoding="utf-8")
        calls_network = "fetch(" in source or "XMLHttpRequest" in source
        assert calls_network == (path.name == "api-client.js"), path.name


def test_js_model_has_no_dom_and_imports_nothing():
    source = _js("period-averages-model.js")
    assert "document." not in source
    assert "window." not in source
    assert _js_imports("period-averages-model.js") == set()


def test_js_view_never_writes_html_and_imports_nothing():
    source = _js("period-averages-view.js")
    assert ".innerHTML" not in source
    assert "insertAdjacentHTML" not in source
    assert _js_imports("period-averages-view.js") == set()


def test_js_page_controller_connects_the_other_modules():
    assert _js_imports("period-averages-page.js") == {
        "./api-client.js",
        "./period-averages-model.js",
        "./period-averages-view.js",
    }


# --- lab 5: machine learning and the analysis pages ------------------------------


def test_ml_imports_no_web_database_or_upper_layer():
    problems = _violations(
        _python_files("ml"),
        (
            "app.controllers",
            "app.services",
            "app.repositories",
            "app.dependencies",
            "app.main",
            "app.models",
            "app.database",
            "fastapi",
            "sqlalchemy",
        ),
    )
    assert problems == []


def test_errors_module_depends_on_nothing():
    assert not any(name.startswith("app.") for name in imported_modules(APP_ROOT / "errors.py"))
    assert "fastapi" not in imported_modules(APP_ROOT / "errors.py")


def test_composition_root_wires_the_lab5_layers():
    composition_root = imported_modules(APP_ROOT / "dependencies.py")
    assert "app.repositories.analysis_repository" in composition_root
    assert "app.services.analysis_service" in composition_root
    assert "app.services.classification_service" in composition_root


def test_lab5_page_controllers_need_no_service_instance_or_database():
    for name in ("analysis_page_controller.py", "classification_page_controller.py"):
        imports = imported_modules(APP_ROOT / "controllers" / name)
        assert "app.dependencies" not in imports, name
        assert not any(module.startswith("app.repositories") for module in imports), name


@pytest.mark.parametrize("page", ["analysis", "classification"])
def test_lab5_js_layers(page: str):
    model, view, controller = f"{page}-model.js", f"{page}-view.js", f"{page}-page.js"
    assert "document." not in _js(model) and "window." not in _js(model)
    assert _js_imports(model) == set()
    assert ".innerHTML" not in _js(view) and "insertAdjacentHTML" not in _js(view)
    assert _js_imports(view) == set()
    assert _js_imports(controller) == {"./api-client.js", f"./{model}", f"./{view}"}
