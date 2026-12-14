import base64
import unittest

from backend import (
    ENCRYPTION_FORMAT_PREFIX,
    NONCE_LENGTH,
    SALT_LENGTH,
    decrypt,
    encrypt,
)

class TestAESGCM(unittest.TestCase):
    def test_round_trip(self):
        cases = [
            "mot de passe de test",
            "àéîø漢字🔐",
            "",
        ]
        
        for plaintext in cases:
            with self.subTest(plaintext=plaintext):
                encrypted = encrypt(plaintext, "clef principale de test")
                self.assertEqual(
                    decrypt(encrypted, "clef principale de test"),
                    plaintext,
                )
    def test_wrong_password_is_rejected(self):
        encrypted = encrypt("secret", "bon mot de passe")
        
        with self.assertRaises(ValueError):
            decrypt(encrypted, "mauvais mot de passe")
            
    def test_modified_ciphertext_is_rejected(self):
        encrypted = encrypt("secret à protéger", "clef principale")
        self.assertTrue(encrypted.startswith(ENCRYPTION_FORMAT_PREFIX))
        
        encoded_payload = encrypted[len(ENCRYPTION_FORMAT_PREFIX):]
        payload = bytearray(base64.b64decode(encoded_payload))
        
        ciphertext_start = SALT_LENGTH + NONCE_LENGTH
        payload[ciphertext_start] ^= 1
        
        tampered = (
            ENCRYPTION_FORMAT_PREFIX
            + base64.b64encode(payload).decode("ascii")
        )
        
        with self.assertRaises(ValueError):
            decrypt(tampered, "clef principale")
    
    def test_same_input_produces_different_ciphertexts(self):
        first = encrypt("secret", "clef principale")
        second = encrypt("secret", "clef principale")
        
        self.assertNotEqual(first, second)
        self.assertEqual(decrypt(first, "clef principale"), "secret")
        self.assertEqual(decrypt(second, "clef principale"), "secret")
        
if __name__ == "__main__":
    unittest.main()
