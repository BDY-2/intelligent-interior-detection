def test_database_enables_foreign_keys_and_wal(temp_db):
    conn = temp_db.get_connection()
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert conn.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
