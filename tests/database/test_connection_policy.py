from concurrent.futures import ThreadPoolExecutor


def test_every_thread_connection_enables_foreign_keys(temp_db):
    def read_pragma(_):
        value = temp_db.get_connection().execute("PRAGMA foreign_keys").fetchone()[0]
        temp_db.close()
        return value

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(read_pragma, range(2))) == [1, 1]
