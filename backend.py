import base64
import binascii
import os
import sqlite3

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from werkzeug.security import check_password_hash, generate_password_hash

# Constants
KEY_LENGTH = 32
SALT_LENGTH = 16
ITERATIONS = 100000
TAG_LENGTH = 16
NONCE_LENGTH = 12
ENCRYPTION_FORMAT_PREFIX = "v1:"
ENCRYPTION_AAD = b"password-manager:v1"

def _require_text(value, field_name, *, allow_whitespace=False):
    if not isinstance(value, str):
        raise ValueError(f"{field_name} doit être du texte")
    
    if not value or (not allow_whitespace and not value.strip()):
        raise ValueError(f"{field_name} est obligatoire")

# Database connection
def get_db_connection():
    conn = sqlite3.connect('password_manager.db')
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

# Key generation from a password
def generate_key(password, salt):
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=KEY_LENGTH,
        salt=salt,
        iterations=ITERATIONS,
    )
    return kdf.derive(password.encode("utf-8"))

# Encrypt a plaintext message (AES-GCM)
def encrypt(plaintext, password):
    salt = os.urandom(SALT_LENGTH)
    key = generate_key(password, salt)
    nonce = os.urandom(NONCE_LENGTH)
    
    ciphertext_and_tag = AESGCM(key).encrypt(
        nonce,
        plaintext.encode("utf-8"),
        ENCRYPTION_AAD,
    )
    
    payload = salt + nonce + ciphertext_and_tag
    encoded_payload = base64.b64encode(payload).decode("ascii")
    
    return ENCRYPTION_FORMAT_PREFIX + encoded_payload

# Decrypt a ciphertext message (AES-GCM)
def decrypt(encrypted_value, password):
    if not encrypted_value.startswith(ENCRYPTION_FORMAT_PREFIX):
        raise ValueError("Format de donnée chiffrée non reconnu.")
    
    encoded_payload = encrypted_value[len(ENCRYPTION_FORMAT_PREFIX):]
    
    try:
        data = base64.b64decode(encoded_payload, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise ValueError("Donnée chiffrée invalide.") from exc
    
    minimum_length = SALT_LENGTH + NONCE_LENGTH + TAG_LENGTH
    if len(data) < minimum_length:
        raise ValueError("Donnée chiffrée trop courte.")
    
    salt = data[:SALT_LENGTH]
    nonce_start = SALT_LENGTH
    nonce_end = nonce_start + NONCE_LENGTH
    nonce = data[nonce_start:nonce_end]
    ciphertext_and_tag = data[nonce_end:]
    
    key = generate_key(password, salt)
    
    try:
        plaintext = AESGCM(key).decrypt(
            nonce,
            ciphertext_and_tag,
            ENCRYPTION_AAD,
        )
    except InvalidTag as exc:
        raise ValueError(
            "Impossible de déchiffrer l'entrée: mot de passe incorrect ou données altérées."
        ) from exc
    
    try:
        return plaintext.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("Le texte déchiffré n'est pas valide.") from exc

# User management functions
def register_user(username, password):
    _require_text(username, "Le nom d'utilisateur")
    _require_text(password, "Le mot de passe principal")
    username = username.strip()
    
    conn = get_db_connection()
    
    try:
        conn.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)',
            (username, generate_password_hash(password))
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()
        
def authenticate_user(username, password):
    _require_text(username, "Le nom d'utilisateur")
    _require_text(password, "Le mot de passe principal")
    username = username.strip()
    
    conn = get_db_connection()
    try:
        user = conn.execute('SELECT password_hash FROM users WHERE username = ?', 
            (username,),
        ).fetchone()
    finally:
        conn.close()
    
    return bool(
        user
        and check_password_hash(user["password_hash"], password)
    )

def get_user_id(username):
    _require_text(username, "Le nom d'utilisateur")
    username = username.strip()
    
    conn = get_db_connection()
    try:
        user = conn.execute('SELECT id FROM users WHERE username = ?',
            (username,),
        ).fetchone()
    finally:
        conn.close()
        
    return user["id"] if user else None

# Password storage functions
def store_password(user_id, site, site_username, site_password, user_password):
    if not isinstance(user_id, int) or user_id <= 0:
        raise ValueError("L'identifiant utilisateur est invalide.")

    _require_text(site, "Le site")
    _require_text(site_username, "Le nom d'utilisateur du site")
    _require_text(site_password, "Le mot de passe du site", allow_whitespace=True)
    _require_text(user_password, "Le mot de passe principal")

    site = site.strip()
    site_username = site_username.strip()
    
    encrypted_site = encrypt(site, user_password)
    encrypted_site_username = encrypt(site_username, user_password)
    encrypted_password = encrypt(site_password, user_password)

    conn = get_db_connection()
    try:
        conn.execute(
            """
            INSERT INTO passwords
                (user_id, site, site_username, encrypted_password)
            VALUES (?, ?, ?, ?)
            """,
            (
                user_id, 
                encrypted_site, 
                encrypted_site_username, 
                encrypted_password),
        )
        conn.commit()
    finally:
        conn.close()
        
def list_passwords(user_id, user_password):
    if not isinstance(user_id, int) or user_id <= 0:
        raise ValueError("L'identifiant utilisateur est invalide")
    _require_text(user_password, "Le mot de passe principal")

    conn = get_db_connection()
    try:
        entries = conn.execute(
            """
            SELECT id, site, site_username
            FROM passwords
            WHERE user_id = ?
            ORDER BY id
            """,
            (user_id,),
        ).fetchall()
    finally:
        conn.close()

    return [
        {
            "id": entry["id"],
            "site": decrypt(entry["site"], user_password),
            "site_username": decrypt(entry["site_username"], user_password),
        }
        for entry in entries
    ]
    
def retrieve_password(user_id, password_id, user_password):
    if not isinstance(user_id, int) or user_id <= 0:
        raise ValueError("L'identifiant utilisateur est invalide")
    if not isinstance(password_id, int) or password_id <= 0:
        raise ValueError("L'identifiant de l'entrée est invalide")
    _require_text(user_password, "Le mot de passe principal")
    
    conn = get_db_connection()
    try:
        entry = conn.execute(
            """
            SELECT encrypted_password
            FROM passwords
            WHERE id = ? AND user_id = ?
            """,
            (password_id, user_id),
        ).fetchone()
    finally:
        conn.close()

    if entry is None:
        return None

    return decrypt(entry["encrypted_password"], user_password)


def delete_password(user_id, password_id):
    if not isinstance(user_id, int) or user_id <= 0:
        raise ValueError("L'identifiant utilisateur est invalide")
    if not isinstance(password_id, int) or password_id <= 0:
        raise ValueError("L'identifiant de l'entrée est invalide")
    
    conn = get_db_connection()
    try:
        cursor = conn.execute(
            "DELETE FROM passwords WHERE id = ? AND user_id = ?",
            (password_id, user_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()
