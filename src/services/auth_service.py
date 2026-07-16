"""认证服务 — 登录、用户管理"""

from database.db_manager import DatabaseManager
from utils.password_utils import hash_password, validate_password, verify_and_upgrade


class AuthService:
    """用户认证与管理"""

    def __init__(self, db: DatabaseManager):
        self.db = db

    # ── 登录 ──────────────────────────────────────────────

    def login(self, username: str, password: str) -> tuple[dict | None, str | None]:
        """
        验证用户登录。
        返回 (user_dict, None) 表示成功，(None, error_msg) 表示失败。
        """
        user = self.db.fetch_one(
            "SELECT * FROM users WHERE username = ?", (username,)
        )
        if user is None:
            return None, "用户不存在"

        if not user["is_active"]:
            return None, "账户已被禁用"

        check = verify_and_upgrade(password, user["password_hash"])
        if not check.valid:
            return None, "用户名或密码错误"
        if check.upgraded_hash:
            with self.db.transaction() as conn:
                conn.execute(
                    "UPDATE users SET password_hash=?, updated_at=datetime('now','localtime') WHERE id=?",
                    (check.upgraded_hash, user["id"]),
                )

        # 不返回密码哈希
        user.pop("password_hash", None)
        return user, None

    # ── 用户 CRUD ─────────────────────────────────────────

    def create_user(
        self, username: str, password: str, role: str, display_name: str = ""
    ) -> tuple[dict | None, str | None]:
        """创建新用户。返回 (user_dict, None) 或 (None, error_msg)"""
        # 校验
        if not username or not username.strip():
            return None, "用户名不能为空"
        password_error = validate_password(password)
        if password_error:
            return None, password_error
        if role not in ("admin", "worker"):
            return None, "无效的角色类型"

        username = username.strip()
        existing = self.db.fetch_one(
            "SELECT id FROM users WHERE username = ?", (username,)
        )
        if existing:
            return None, f"用户名 '{username}' 已存在"

        try:
            password_hash = hash_password(password)
            cursor = self.db.execute(
                """INSERT INTO users (username, password_hash, role, display_name)
                   VALUES (?, ?, ?, ?)""",
                (username, password_hash, role, display_name or username),
            )
            self.db.commit()
            user = self.db.fetch_one(
                "SELECT id, username, role, display_name, is_active, created_at FROM users WHERE id = ?",
                (cursor.lastrowid,),
            )
            return user, None
        except Exception as e:
            return None, str(e)

    def get_user_by_id(self, user_id: int) -> dict | None:
        """根据 ID 获取用户"""
        return self.db.fetch_one(
            "SELECT id, username, role, display_name, is_active, created_at FROM users WHERE id = ?",
            (user_id,),
        )

    def get_all_users(self) -> list[dict]:
        """获取所有用户（含已禁用）"""
        return self.db.fetch_all(
            """SELECT id, username, role, display_name, is_active, created_at
                FROM users ORDER BY created_at DESC"""
        )

    def get_active_users(self, role: str = None) -> list[dict]:
        """获取活跃用户"""
        if role:
            return self.db.fetch_all(
                """SELECT id, username, role, display_name, is_active, created_at
                    FROM users WHERE is_active = 1 AND role = ? ORDER BY created_at DESC""",
                (role,),
            )
        return self.db.fetch_all(
            """SELECT id, username, role, display_name, is_active, created_at
                FROM users WHERE is_active = 1 ORDER BY created_at DESC"""
        )

    def disable_user(self, user_id: int) -> str | None:
        """禁用用户账户"""
        user = self.get_user_by_id(user_id)
        if user is None:
            return "用户不存在"
        if user["role"] == "admin":
            # 检查是否是最后一个活跃管理员
            admins = self.db.fetch_one(
                "SELECT COUNT(*) AS cnt FROM users WHERE role = 'admin' AND is_active = 1 AND id != ?",
                (user_id,),
            )
            if admins["cnt"] == 0:
                return "不能禁用最后一个管理员账户"
        self.db.execute(
            "UPDATE users SET is_active = 0, updated_at = datetime('now', 'localtime') WHERE id = ?",
            (user_id,),
        )
        self.db.commit()
        return None

    def enable_user(self, user_id: int) -> str | None:
        """启用用户账户"""
        user = self.get_user_by_id(user_id)
        if user is None:
            return "用户不存在"
        self.db.execute(
            "UPDATE users SET is_active = 1, updated_at = datetime('now', 'localtime') WHERE id = ?",
            (user_id,),
        )
        self.db.commit()
        return None

    def update_user(
        self, user_id: int, display_name: str = None, role: str = None
    ) -> str | None:
        """更新用户信息"""
        user = self.get_user_by_id(user_id)
        if user is None:
            return "用户不存在"

        updates = []
        params = []
        if display_name is not None:
            updates.append("display_name = ?")
            params.append(display_name)
        if role is not None:
            if role not in ("admin", "worker"):
                return "无效的角色类型"
            # 如果要改掉最后一个 admin 的 admin 角色，阻止
            if user["role"] == "admin" and role != "admin":
                admins = self.db.fetch_one(
                    "SELECT COUNT(*) AS cnt FROM users WHERE role = 'admin' AND is_active = 1 AND id != ?",
                    (user_id,),
                )
                if admins["cnt"] == 0:
                    return "不能移除最后一个管理员的角色"
            updates.append("role = ?")
            params.append(role)

        if not updates:
            return None

        updates.append("updated_at = datetime('now', 'localtime')")
        params.append(user_id)
        self.db.execute(
            f"UPDATE users SET {', '.join(updates)} WHERE id = ?", tuple(params)
        )
        self.db.commit()
        return None

    def change_password(self, user_id: int, new_password: str) -> str | None:
        """修改密码"""
        password_error = validate_password(new_password)
        if password_error:
            return password_error
        self.db.execute(
            "UPDATE users SET password_hash = ?, updated_at = datetime('now', 'localtime') WHERE id = ?",
            (hash_password(new_password), user_id),
        )
        self.db.commit()
        return None
