
import os
import sqlite3
import hashlib
import hmac
import secrets

from pathlib import Path
from datetime import datetime
from contextlib import contextmanager


BASE_DIR = Path(__file__).resolve().parent

_db_setting = Path(
    os.getenv(
        "DATABASE_PATH",
        str(BASE_DIR / "app_data" / "voice_agent.db")
    )
)

DATABASE_PATH = (
    _db_setting if _db_setting.is_absolute()
    else BASE_DIR / _db_setting
)

DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)


@contextmanager
def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


# -----------------------------
# PASSWORD SECURITY
# -----------------------------

def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_bytes(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        200_000
    )

    return salt.hex(), password_hash.hex()


def verify_password(password, salt_hex, password_hash_hex):
    try:
        salt = bytes.fromhex(salt_hex)
        _, calculated_hash = hash_password(password, salt)

        return hmac.compare_digest(
            calculated_hash,
            password_hash_hex
        )
    except (ValueError, TypeError):
        return False


# -----------------------------
# DATABASE INITIALIZATION
# -----------------------------

def initialize_database():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user',
                active INTEGER NOT NULL DEFAULT 1,
                contact TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
        """)

        # Migrate existing databases without deleting user accounts.
        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(users)"
            ).fetchall()
        }

        if "contact" not in columns:
            connection.execute("""
                ALTER TABLE users
                ADD COLUMN contact TEXT DEFAULT ''
            """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                rating INTEGER NOT NULL,
                category TEXT NOT NULL,
                comment TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)


# -----------------------------
# ADMIN / USER ACCOUNT CREATION
# -----------------------------

def create_user(username, password, role="user"):

    username = username.strip()

    if not username or not password:
        return False, "Username and password are required."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    if role not in ("admin", "user"):
        return False, "Invalid account role."

    salt, password_hash = hash_password(password)

    try:
        with get_connection() as connection:
            connection.execute("""
                INSERT INTO users
                (username, password_hash, salt, role,
                 active, contact, created_at)
                VALUES (?, ?, ?, ?, 1, '', ?)
            """, (
                username,
                password_hash,
                salt,
                role,
                datetime.now().isoformat(timespec="seconds")
            ))

        return True, "Account created successfully."

    except sqlite3.IntegrityError:
        return False, "That username already exists."


# -----------------------------
# PUBLIC REGISTRATION
# -----------------------------

def register_user(username, password, contact=""):

    username = username.strip()
    contact = (contact or "").strip()

    if not username or not password:
        return False, "Username and password are required."

    if len(username) < 3:
        return False, "Username must contain at least 3 characters."

    if len(username) > 30:
        return False, "Username cannot exceed 30 characters."

    if any(character.isspace() for character in username):
        return False, "Username cannot contain spaces."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    salt, password_hash = hash_password(password)

    try:
        with get_connection() as connection:
            connection.execute("""
                INSERT INTO users
                (username, password_hash, salt, role,
                 active, contact, created_at)
                VALUES (?, ?, ?, 'user', 0, ?, ?)
            """, (
                username,
                password_hash,
                salt,
                contact,
                datetime.now().isoformat(timespec="seconds")
            ))

        return (
            True,
            "Registration successful. Your account is waiting for admin approval."
        )

    except sqlite3.IntegrityError:
        return False, "That username already exists. Please choose another."


# -----------------------------
# LOGIN AUTHENTICATION
# -----------------------------

def authenticate_user(username, password):

    username = username.strip()

    if not username or not password:
        return None

    try:
        with get_connection() as connection:

            user = connection.execute("""
                SELECT
                    id,
                    username,
                    password_hash,
                    salt,
                    role,
                    active
                FROM users
                WHERE LOWER(username) = LOWER(?)
            """, (username,)).fetchone()

        if not user:
            return None

        if not verify_password(
            password,
            user["salt"],
            user["password_hash"]
        ):
            return None

        if not bool(user["active"]):
            return None

        return {
            "id": user["id"],
            "username": user["username"],
            "role": user["role"]
        }

    except sqlite3.Error as error:
        print(f"VOXCRIPT login database error: {error}")
        return None


# -----------------------------
# ADMIN USER MANAGEMENT
# -----------------------------

def get_all_users():

    with get_connection() as connection:
        return connection.execute("""
            SELECT id, username, role, active, contact, created_at
            FROM users
            ORDER BY id DESC
        """).fetchall()


def set_user_active(user_id, active):

    with get_connection() as connection:
        connection.execute("""
            UPDATE users
            SET active = ?
            WHERE id = ? AND role = 'user'
        """, (1 if active else 0, user_id))


# -----------------------------
# FEEDBACK
# -----------------------------

def save_feedback(user, rating, category, comment):

    with get_connection() as connection:
        connection.execute("""
            INSERT INTO feedback
            (user_id, username, rating, category, comment, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            user["id"],
            user["username"],
            rating,
            category,
            comment.strip(),
            datetime.now().isoformat(timespec="seconds")
        ))


def get_all_feedback():

    with get_connection() as connection:
        return connection.execute("""
            SELECT *
            FROM feedback
            ORDER BY id DESC
        """).fetchall()


# -----------------------------
# INITIALIZE DATABASE
# -----------------------------

initialize_database()
