from runtime.app_instance import SingleInstanceGuard
from runtime.service_health import HealthResult, StatusState, wait_until_healthy
from runtime.shutdown_coordinator import ShutdownCoordinator


def test_single_instance_guard_rejects_second_owner(tmp_path):
    first = SingleInstanceGuard("test", tmp_path); second = SingleInstanceGuard("test", tmp_path)
    assert first.acquire(); assert not second.acquire(); first.release(); assert second.acquire(); second.release()


def test_health_waits_for_probe_instead_of_fixed_sleep():
    calls = []
    def probe():
        calls.append(1)
        return HealthResult(StatusState.READY if len(calls) == 4 else StatusState.BUSY, "")
    result = wait_until_healthy(probe, timeout_s=1, interval_s=.001)
    assert result.state is StatusState.READY
    assert len(calls) == 4


def test_health_result_records_creation_time():
    result = HealthResult(StatusState.READY, "ok")

    assert result.checked_at.year > 2000


def test_shutdown_order_is_deterministic():
    calls = []; coordinator = ShutdownCoordinator()
    for order, name in enumerate(("inference", "camera", "tasks", "mcp", "database")):
        coordinator.register(name, lambda name=name: calls.append(name) or True, order)
    report = coordinator.shutdown()
    assert calls == ["inference", "camera", "tasks", "mcp", "database"]
    assert report.ok
