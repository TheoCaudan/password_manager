import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import backend

class TestBackendDatabase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_password_manager.db"
        
        conn = self.connect()
        conn.executescript(
            """
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            );
        
            CREATE TABLE passwords (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                site TEXT NOT NULL,
                site_username TEXT NOT NULL,
                encrypted_password TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id)
            );
            """
        )
        tables = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }
        self.assertIn("passwords", tables)
        conn.close()
                
        self.connection_patch = patch(
            "backend.get_db_connection",
            side_effect=self.connect,
        )
        self.connection_patch.start()
        self.addCleanup(self.connection_patch.stop)
        self.addCleanup(self.temp_dir.cleanup)
        
    def connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn
    
    def test_register_and_authenticate_user(self):
        self.assertTrue(backend.register_user(" alice ", "master-secret"))
        self.assertTrue(backend.authenticate_user("alice", "master-secret"))
        self.assertFalse(backend.authenticate_user("alice", "wrong-secret"))
        self.assertFalse(backend.register_user("alice", "another-secret"))
        
    def test_empty_registration_fields_are_rejected(self):
        with self.assertRaises(ValueError):
            backend.register_user("     ", "master-secret")
            
        with self.assertRaises(ValueError):
            backend.register_user("alice", "")
            
    def test_store_list_retrieve_and_delete_password(self):
        backend.register_user("alice", "master-secret")
        user_id = backend.get_user_id("alice")
        
        backend.store_password(
            user_id,
            "   Example Site  ",
            "   alice@example.com  ",
            "site-secret",
            "master-secret",
        )
        
        entries = backend.list_passwords(user_id, "master-secret")
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["site"], "Example Site")
        self.assertEqual(entries[0]["site_username"], "alice@example.com")
        
        self.assertEqual(
            backend.retrieve_password(
                user_id,
                entries[0]["id"],
                "master-secret",
            ),
            "site-secret",
        )
        
        self.assertTrue(backend.delete_password(user_id, entries[0]["id"]))
        self.assertEqual(backend.list_passwords(user_id, "master-secret"), [],)
        
    def test_user_cannot_retrieve_or_delete_another_users_entry(self):
        backend.register_user("alice", "alice-master")
        backend.register_user("bob", "bob-master")
        
        alice_id = backend.get_user_id("alice")
        bob_id = backend.get_user_id("bob")
        
        backend.store_password(
            alice_id,
            "Example",
            "alice@example.com",
            "secret",
            "alice-master",
        )
        entry = backend.list_passwords(alice_id, "alice-master")[0]
        
        self.assertIsNone(
            backend.retrieve_password(bob_id, entry["id"], "bob-master")
        )
        self.assertFalse(backend.delete_password(bob_id, entry["id"]))
        self.assertEqual(len(backend.list_passwords(alice_id, "alice-master")), 1,)
    
    def test_empty_site_fields_are_rejected(self):
        backend.register_user("alice", "master-secret")
        user_id = backend.get_user_id("alice")
        
        with self.assertRaises(ValueError):
            backend.store_password(
                user_id,
                "",
                "alice@example.com",
                "site-secret",
                "master-secret",
            )
            
        with self.assertRaises(ValueError):
            backend.store_password(
                user_id,
                "Example",
                "   ",
                "site-secret",
                "master-secret",
            )
            
if __name__ == "__main__":
    unittest.main()
