import hashlib

from services.auth_service import AuthService


def test_legacy_sha256_is_upgraded_after_successful_login(temp_db):
    legacy = hashlib.sha256(b"correct123").hexdigest()
    user_id = temp_db.execute(
        "INSERT INTO users(username,password_hash,role,display_name) VALUES(?,?,?,?)",
        ("legacy", legacy, "admin", "Legacy"),
    ).lastrowid
    temp_db.commit()
    user, error = AuthService(temp_db).login("legacy", "correct123")
    assert error is None and user["id"] == user_id
    stored = temp_db.fetch_one("SELECT password_hash FROM users WHERE id=?", (user_id,))
    assert stored["password_hash"].startswith("$2")


def test_new_password_requires_letters_and_numbers(temp_db):
    service = AuthService(temp_db)
    _, error = service.create_user("weak", "abcdefgh", "worker")
    assert "字母和数字" in error
