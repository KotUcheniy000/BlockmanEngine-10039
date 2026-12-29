
from __future__ import annotations

import hashlib
import hmac
import secrets
import sqlite3
import threading
import time
from pathlib import Path


class AdminStore:
    """SQLite accounts, local admin bootstrap and global chat announcements."""

    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "accounts.sqlite3"
        self.password_file = self.data_dir / "admin_initial_password.txt"
        self._lock = threading.RLock()
        self._sessions: dict[str, tuple[int, float]] = {}
        self._init_db()

    def _connect(self):
        db = sqlite3.connect(self.db_path, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA foreign_keys=ON")
        return db

    @staticmethod
    def _hash_password(password: str, salt: bytes | None = None) -> str:
        salt = salt or secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 240_000)
        return salt.hex() + "$" + digest.hex()

    @staticmethod
    def _verify_password(password: str, encoded: str) -> bool:
        try:
            salt_hex, digest_hex = encoded.split("$", 1)
            actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 240_000)
            return hmac.compare_digest(actual.hex(), digest_hex)
        except (ValueError, TypeError):
            return False

    def _init_db(self):
        with self._lock, self._connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS accounts(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'player' CHECK(role IN ('player','admin')),
                    gcubes INTEGER NOT NULL DEFAULT 0,
                    dress_tokens INTEGER NOT NULL DEFAULT 0,
                    vip_level INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL,
                    is_banned INTEGER NOT NULL DEFAULT 0,
                    ban_until REAL,
                    ban_reason TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS announcements(
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    game_id TEXT NOT NULL DEFAULT '*',
                    message TEXT NOT NULL,
                    created_at REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_announcement_id ON announcements(id);
            """)
            row = db.execute("SELECT id FROM accounts WHERE username='admin'").fetchone()
            if row is None:
                password = secrets.token_urlsafe(18)
                db.execute(
                    "INSERT INTO accounts(username,password_hash,role,gcubes,dress_tokens,vip_level,created_at) VALUES(?,?,?,?,?,?,?)",
                    ("admin", self._hash_password(password), "admin", -1, -1, 10, time.time()),
                )
                self.password_file.write_text(
                    "Enz1GO local admin bootstrap\n"
                    "URL: http://127.0.0.1:8080/admin\n"
                    "Username: admin\n"
                    f"Password: {password}\n"
                    "Keep this file private. The admin panel is loopback-only.\n",
                    encoding="utf-8",
                )

    @staticmethod
    def _safe_account(row):
        return {
            "id": int(row["id"]),
            "username": row["username"],
            "role": row["role"],
            "gcubes": int(row["gcubes"]),
            "dress_tokens": int(row["dress_tokens"]),
            "vip_level": int(row["vip_level"]),
            "created_at": float(row["created_at"]),
            "is_banned": bool(row["is_banned"]),
            "ban_until": row["ban_until"],
            "ban_reason": row["ban_reason"] or "",
        }

    def _ban_error(self, row):
        if not row["is_banned"]:
            return None
        until = row["ban_until"]
        if until is None:
            return "Account permanently banned: " + (row["ban_reason"] or "No reason specified")
        if float(until) > time.time():
            return "Account banned until " + time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(until)) + ": " + (row["ban_reason"] or "")
        return None

    def register(self, username: str, password: str):
        username = str(username or "").strip()
        password = str(password or "")
        if not 3 <= len(username) <= 24 or not all(c.isalnum() or c in "._-" for c in username):
            raise ValueError("Username must be 3-24 letters, digits, dot, underscore or hyphen")
        if len(password) < 8 or len(password) > 256:
            raise ValueError("Password must contain 8-256 characters")
        with self._lock, self._connect() as db:
            try:
                cur = db.execute(
                    "INSERT INTO accounts(username,password_hash,created_at) VALUES(?,?,?)",
                    (username, self._hash_password(password), time.time()),
                )
            except sqlite3.IntegrityError:
                raise ValueError("Username already exists")
            row = db.execute("SELECT * FROM accounts WHERE id=?", (cur.lastrowid,)).fetchone()
            return self._safe_account(row)

    def login(self, username: str, password: str):
        with self._lock, self._connect() as db:
            row = db.execute("SELECT * FROM accounts WHERE username=?", (str(username or "").strip(),)).fetchone()
            if row is None or not self._verify_password(str(password or ""), row["password_hash"]):
                raise PermissionError("Invalid username or password")
            ban_error = self._ban_error(row)
            if ban_error:
                raise PermissionError(ban_error)
            token = secrets.token_urlsafe(32)
            self._sessions[token] = (int(row["id"]), time.time() + 7 * 86400)
            return {"token": token, "expires_in": 604800, "account": self._safe_account(row)}

    def account_for_token(self, token: str):
        with self._lock:
            session = self._sessions.get(token)
            if not session:
                return None
            account_id, expires = session
            if expires <= time.time():
                self._sessions.pop(token, None)
                return None
        with self._connect() as db:
            row = db.execute("SELECT * FROM accounts WHERE id=?", (account_id,)).fetchone()
            if row is None or self._ban_error(row):
                with self._lock:
                    self._sessions.pop(token, None)
                return None
            return self._safe_account(row)

    def create_account(self, username: str, password: str, role="player"):
        role = str(role)
        if role not in ("player", "admin"):
            raise ValueError("Role must be player or admin")
        account = self.register(username, password)
        if role != "player":
            return self.update_account(account["id"], {"role": role})
        return account

    def list_accounts(self):
        with self._lock, self._connect() as db:
            db.execute(
                "UPDATE accounts SET is_banned=0,ban_until=NULL,ban_reason='' "
                "WHERE is_banned=1 AND ban_until IS NOT NULL AND ban_until<=?",
                (time.time(),),
            )
            rows = db.execute("SELECT * FROM accounts ORDER BY id").fetchall()
            return [self._safe_account(row) for row in rows]

    def update_account(self, account_id: int, values: dict):
        allowed = {"role", "gcubes", "dress_tokens", "vip_level"}
        update = {k: values[k] for k in values if k in allowed}
        if not update:
            raise ValueError("No editable fields supplied")
        if "role" in update and update["role"] not in ("player", "admin"):
            raise ValueError("Role must be player or admin")
        for key in ("gcubes", "dress_tokens", "vip_level"):
            if key in update:
                update[key] = int(update[key])
                if key == "vip_level" and update[key] < 0:
                    raise ValueError("VIP level cannot be negative")
                if key != "vip_level" and update[key] < -1:
                    raise ValueError("Currency must be -1 (unlimited) or non-negative")
        cols = ",".join(f"{key}=?" for key in update)
        with self._lock, self._connect() as db:
            current = db.execute("SELECT username,role FROM accounts WHERE id=?", (int(account_id),)).fetchone()
            if current is None:
                raise KeyError("Account not found")
            if current["username"].lower() == "admin" and update.get("role", "admin") != "admin":
                raise ValueError("Bootstrap admin role cannot be downgraded")
            cur = db.execute(f"UPDATE accounts SET {cols} WHERE id=?", (*update.values(), int(account_id)))
            if cur.rowcount != 1:
                raise KeyError("Account not found")
            row = db.execute("SELECT * FROM accounts WHERE id=?", (int(account_id),)).fetchone()
            return self._safe_account(row)

    def delete_account(self, account_id: int):
        with self._lock, self._connect() as db:
            row = db.execute("SELECT username FROM accounts WHERE id=?", (int(account_id),)).fetchone()
            if not row:
                raise KeyError("Account not found")
            if row["username"].lower() == "admin":
                raise ValueError("Bootstrap admin account cannot be deleted")
            db.execute("DELETE FROM accounts WHERE id=?", (int(account_id),))
            for token, (uid, _) in list(self._sessions.items()):
                if uid == int(account_id):
                    self._sessions.pop(token, None)
            return True

    def ban_account(self, account_id: int, duration_seconds, reason: str):
        reason = str(reason or "").strip()[:500]
        if not reason:
            raise ValueError("Ban reason is required")
        until = None if duration_seconds is None else time.time() + max(0, int(duration_seconds))
        with self._lock, self._connect() as db:
            current = db.execute("SELECT username FROM accounts WHERE id=?", (int(account_id),)).fetchone()
            if current is None:
                raise KeyError("Account not found")
            if current["username"].lower() == "admin":
                raise ValueError("Bootstrap admin account cannot be banned")
            cur = db.execute(
                "UPDATE accounts SET is_banned=1,ban_until=?,ban_reason=? WHERE id=?",
                (until, reason, int(account_id)),
            )
            if cur.rowcount != 1:
                raise KeyError("Account not found")
            for token, (uid, _) in list(self._sessions.items()):
                if uid == int(account_id):
                    self._sessions.pop(token, None)
            row = db.execute("SELECT * FROM accounts WHERE id=?", (int(account_id),)).fetchone()
            return self._safe_account(row)

    def unban_account(self, account_id: int):
        with self._lock, self._connect() as db:
            cur = db.execute(
                "UPDATE accounts SET is_banned=0,ban_until=NULL,ban_reason='' WHERE id=?",
                (int(account_id),),
            )
            if cur.rowcount != 1:
                raise KeyError("Account not found")
            row = db.execute("SELECT * FROM accounts WHERE id=?", (int(account_id),)).fetchone()
            return self._safe_account(row)

    def broadcast(self, game_id: str, message: str):
        game_id = str(game_id or "*").strip()
        message = str(message or "").strip()
        if game_id != "*" and game_id != "g1048":
            raise ValueError("Only global (*) and implemented game g1048 are currently supported")
        if not message or len(message) > 500:
            raise ValueError("Message must contain 1-500 characters")
        with self._lock, self._connect() as db:
            cur = db.execute(
                "INSERT INTO announcements(game_id,message,created_at) VALUES(?,?,?)",
                (game_id, message, time.time()),
            )
            return {"id": int(cur.lastrowid), "game_id": game_id, "message": message, "created_at": time.time()}

    def get_announcements(self, after_id: int = 0, game_id: str = "g1048", limit: int = 100):
        after_id = max(0, int(after_id))
        limit = min(200, max(1, int(limit)))
        with self._connect() as db:
            rows = db.execute(
                "SELECT id,game_id,message,created_at FROM announcements "
                "WHERE id>? AND (game_id='*' OR game_id=?) ORDER BY id LIMIT ?",
                (after_id, str(game_id), limit),
            ).fetchall()
            return [dict(row) for row in rows]