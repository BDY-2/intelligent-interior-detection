from scripts.soak_test import is_report_healthy


def test_soak_acceptance_enforces_memory_and_thread_limits():
    healthy = {"errors": [], "end_threads": 2, "start_threads": 1, "rss_growth_percent": 10.0}
    memory_leak = {**healthy, "rss_growth_percent": 10.01}
    thread_leak = {**healthy, "end_threads": 3}

    assert is_report_healthy(healthy)
    assert not is_report_healthy(memory_leak)
    assert not is_report_healthy(thread_leak)
