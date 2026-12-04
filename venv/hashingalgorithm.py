# Script for password hashing and authentication.
# Imported modules: hashlib for SHA256, secrets for random salts, sqlite3 for database.
import hashlib
import secrets
import sqlite3
class PasswordHasher:
    '''Class for handling password hashing, salting, and verification.'''
    def __init__(self, rounds: int = 6):
        '''Initialize the hasher with number of rounds.'''
        # Set rounds for hashing
        self.rounds = rounds

    def generate_salt(self) -> str:
        '''Generate a random salt for passwords.'''
        return secrets.token_hex(2)

    def sha256_hash(self, data: bytes) -> bytes:
        '''Compute SHA256 hash of the data.'''
        return hashlib.sha256(data).digest()

    def mix_state(self, state: int, value: int) -> int:
        '''Mix the state with a value for additional security.'''
        state ^= value
        state = ((state << 7) | (state >> (64 - 7))) & ((1 << 64) - 1)
        state = (state * 0x9E3779B97F4A7C15) & ((1 << 64) - 1)
        return state

    def hash_password(self, password: str, salt: str) -> str:
        '''Hash the password with salt using custom algorithm.'''
        combined = (password + salt).encode("utf-8")
        hash_bytes = self.sha256_hash(combined)
        state = int.from_bytes(hash_bytes[:8], byteorder="big")

        for _ in range(self.rounds):
            for byte in hash_bytes:
                state = self.mix_state(state, byte)
            hash_bytes = self.sha256_hash(state.to_bytes(8, byteorder="big"))

        return f"{state:016x}"

    def create_password_record(self, password: str) -> dict:
        '''Create a record with salt and hash for a password.'''
        salt = self.generate_salt()
        return {
            "salt": salt,
            "hash": self.hash_password(password, salt),
        }

    def verify_password(self, input_password: str, stored_salt: str, stored_hash: str) -> bool:
        '''Verify if input password matches the stored hash.'''
        return self.hash_password(input_password, stored_salt) == stored_hash


class AuthBackend:
    '''Class for authentication backend using USER table.'''
    def __init__(self, db_path: str, hasher: PasswordHasher | None = None):
        '''Initialize the backend with database path and hasher.'''
        # Connect to database
        self.connect_db = sqlite3.connect(db_path)
        self.cursor = self.connect_db.cursor()
        # Enable foreign keys
        self.cursor.execute("PRAGMA foreign_keys = ON;")
        # Set hasher, default to PasswordHasher
        self.hasher = hasher or PasswordHasher()

    def user_exists(self, username: str) -> bool:
        '''Check if a user exists in the database.'''
        self.cursor.execute("SELECT 1 FROM USER WHERE username = ? LIMIT 1;", (username,))
        return self.cursor.fetchone() is not None

    def get_user_credentials(self, username: str):
        '''Retrieve user's credentials from database.'''
        self.cursor.execute(
            """
            SELECT userID, salt, hashedPassword
            FROM USER
            WHERE username = ?
            LIMIT 1;
            """,
            (username,),
        )
        return self.cursor.fetchone()

    def create_user_account(self, username: str, password: str) -> int:
        '''Create a new user account in database.'''
        record = self.hasher.create_password_record(password)
        self.cursor.execute(
            """
            INSERT INTO USER (username, salt, hashedPassword)
            VALUES (?, ?, ?);
            """,
            (username, record["salt"], record["hash"]),
        )
        self.connect_db.commit()
        return self.cursor.lastrowid

    def verify_login(self, username: str, password: str):
        '''Verify login credentials.'''
        user = self.get_user_credentials(username)
        if not user:
            return None
        user_id, salt, stored_hash = user
        if self.hasher.verify_password(password, str(salt), stored_hash):
            return user_id
        return None

    def close(self):
        '''Close the database connection.'''
        self.connect_db.close()








