"""Тесты архитектуры: слои, направление зависимостей и правило «интерфейсы — только ABC»."""

import ast
import builtins
import dataclasses
import importlib
import inspect
from abc import ABC
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "src"
APP = SRC / "app"

# слой -> запрещённые префиксы импортов
FORBIDDEN = {
    "domain": (
        "fastapi", "sqlalchemy", "pydantic", "alembic",
        "app.application", "app.datasource", "app.infrastructure", "app.presentation",
    ),
    "application": (
        "fastapi", "sqlalchemy", "pydantic", "alembic",
        "app.datasource", "app.infrastructure", "app.presentation",
    ),
    "datasource": ("fastapi", "app.presentation", "app.infrastructure"),
    "presentation": ("sqlalchemy", "alembic", "app.datasource", "app.infrastructure"),
}  # fmt: skip

# внутри слоя модуль не должен знать про «старшие» модули: reports -> projects -> common
MODULE_ORDER = {"common": (), "projects": ("reports",), "reports": ()}
MODULE_FORBIDDEN = {
    "common": ("projects", "reports"),
    "projects": ("reports",),
    "reports": (),
}


def imports_of(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.append(node.module)
    return found


def py_files(layer: str) -> list[Path]:
    return sorted((APP / layer).rglob("*.py"))


def _violates(imported: str, prefix: str) -> bool:
    return imported == prefix or imported.startswith(prefix + ".")


@pytest.mark.parametrize("layer", FORBIDDEN)
def test_layer_does_not_import_forbidden_packages(layer):
    violations = [
        f"{path.relative_to(APP)} -> {imported}"
        for path in py_files(layer)
        for imported in imports_of(path)
        if any(_violates(imported, p) for p in FORBIDDEN[layer])
    ]
    assert not violations, "\n".join(violations)


@pytest.mark.parametrize("layer", ["domain", "application", "datasource", "presentation"])
def test_modules_depend_only_in_one_direction(layer):
    violations = []
    for module, forbidden in MODULE_FORBIDDEN.items():
        for path in sorted((APP / layer / module).rglob("*.py")):
            for imported in imports_of(path):
                for other in forbidden:
                    if _violates(imported, f"app.{layer}.{other}"):
                        violations.append(f"{path.relative_to(APP)} -> {imported}")
    assert not violations, "\n".join(violations)


INTERFACE_MODULES = [
    "app.application.common.ports",
    "app.application.projects.ports",
    "app.application.reports.ports",
    "app.application.unit_of_work",
    "app.application.use_case_factory",
    "app.domain.projects.interfaces",
    "app.domain.reports.interfaces",
]


def _classes_defined_in(module_name: str):
    module = importlib.import_module(module_name)
    return [
        cls
        for _, cls in inspect.getmembers(module, inspect.isclass)
        if cls.__module__ == module_name
    ]


@pytest.mark.parametrize("module_name", INTERFACE_MODULES)
def test_every_interface_is_an_abc_with_abstract_methods(module_name):
    # в модулях контрактов рядом с интерфейсами лежат типы их входов/выходов (dataclass'ы)
    classes = [c for c in _classes_defined_in(module_name) if not dataclasses.is_dataclass(c)]
    assert classes, f"в {module_name} нет интерфейсов"
    for cls in classes:
        assert issubclass(cls, ABC), f"{cls.__name__} не наследуется от ABC"
        assert cls.__abstractmethods__, f"{cls.__name__} не имеет абстрактных методов"


def _names_used(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    return names | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}


def test_protocol_is_not_used_anywhere():
    offenders = [str(p.relative_to(APP)) for p in APP.rglob("*.py") if "Protocol" in _names_used(p)]
    assert not offenders, offenders


def test_every_repository_and_calculator_implementation_extends_its_abc():
    from app.application.common.ports import Clock, IdGenerator, Seeder
    from app.application.projects import ports as project_ports
    from app.application.reports import ports as report_ports
    from app.application.unit_of_work import UnitOfWork

    expected = {
        "app.datasource.projects.repositories": (
            project_ports.ProjectRepository,
            project_ports.ProjectChangeRepository,
            project_ports.EventRepository,
            project_ports.IndicatorRepository,
            project_ports.ReferenceDataRepository,
        ),
        "app.datasource.reports.repositories": (report_ports.ReportRepository,),
        "app.datasource.unit_of_work": (UnitOfWork,),
        "app.infrastructure.adapters": (Clock, IdGenerator),
        "app.datasource.reference_seeder": (Seeder,),
    }
    for module_name, abcs in expected.items():
        implementations = _classes_defined_in(module_name)
        for abc_cls in abcs:
            assert any(issubclass(c, abc_cls) for c in implementations), (
                f"{module_name}: нет реализации {abc_cls.__name__}"
            )
        for cls in implementations:
            assert not inspect.isabstract(cls), f"{cls.__name__} остался абстрактным"


BUILTIN_NAMES = {name for name in dir(builtins) if not name.startswith("_")}


def test_no_builtin_names_are_shadowed():
    """Параметры, атрибуты классов и переменные не называются как встроенные имена (id, type, input…)."""
    offenders = []
    for path in sorted(APP.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.arg) and node.arg in BUILTIN_NAMES:
                offenders.append(f"{path.relative_to(APP)}:{node.lineno} параметр {node.arg}")
            elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                if node.id in BUILTIN_NAMES:
                    offenders.append(f"{path.relative_to(APP)}:{node.lineno} имя {node.id}")
    assert not offenders, "\n".join(offenders)
