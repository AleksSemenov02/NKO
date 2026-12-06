"""Конкурентные запросы: блокировка строки гарантирует корректность read-modify-write."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from threading import Barrier

from app.application.projects.dto import UpdateProjectInput
from app.application.reports.dto import BuildReportInput, SubmitReportInput
from app.datasource.unit_of_work import SqlAlchemyUnitOfWork
from app.domain.common.exceptions import ReportAlreadyApprovedError
from tests.unit.application.conftest import App

THREADS = 6


def _run_parallel(session_factory, worker):
    """Запускает worker(app) в THREADS потоках; у каждого свой UnitOfWork (своя сессия)."""
    barrier = Barrier(THREADS)

    def task(n):
        barrier.wait()
        return worker(App(SqlAlchemyUnitOfWork(session_factory)), n)

    with ThreadPoolExecutor(THREADS) as pool:
        return list(pool.map(task, range(THREADS)))


def test_parallel_submits_approve_exactly_once(app, session_factory):
    p = app.project()
    e = app.event(p.project_id)
    app.indicator(p.project_id, e.event_id)
    r = app.build_report.execute(
        BuildReportInput(p.project_id, date(2026, 1, 1), date(2026, 12, 31))
    )

    def worker(a, _):
        try:
            a.submit_report.execute(SubmitReportInput(r.report_id))
            return "ok"
        except ReportAlreadyApprovedError:
            return "conflict"

    results = _run_parallel(session_factory, worker)
    assert results.count("ok") == 1 and results.count("conflict") == THREADS - 1


def test_parallel_updates_keep_history_chain_consistent(app, session_factory):
    p = app.project()

    def worker(a, n):
        a.update_project.execute(UpdateProjectInput(p.project_id, a.card(name=f"Имя {n}")))

    _run_parallel(session_factory, worker)

    with app.uow as u:
        log = u.project_changes.list_by_project(p.project_id)
        final = u.projects.get(p.project_id)
    names = [c for c in log if c.field_name == "name"]
    assert 1 <= len(names) <= THREADS
    # цепочка без разрывов: old каждой записи == new предыдущей, первая стартует с исходного имени
    assert names[0].old_value == "Помощь семьям"
    for prev, cur in zip(names, names[1:], strict=False):
        assert cur.old_value == prev.new_value
    assert final.name == names[-1].new_value
