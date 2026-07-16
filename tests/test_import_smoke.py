def test_main_imports_without_starting_event_loop():
    import main

    assert callable(main.main)
