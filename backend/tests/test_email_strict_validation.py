import unittest
from pydantic import ValidationError
from app.schemas.auth import UserRegisterRequest


class TestEmailValidation(unittest.TestCase):
    def test_valid_emails(self):
        valid_cases = [
            "azrielalbian23@gmail.com",
            "john.doe@gmail.com",
            "mahasiswa@kampus.ac.id",
            "user.name+tag@company.co.id",
        ]
        for em in valid_cases:
            req = UserRegisterRequest(full_name="User", email=em, password="Password123!")
            self.assertEqual(req.email, em)

    def test_invalid_gmail_special_characters(self):
        # Tanda bintang, garis bawah, tanda seru tidak boleh di Gmail
        invalid_gmail = [
            "azrielalbian*@gmail.com",
            "azriel_albian@gmail.com",
            "azriel-albian@gmail.com",
            "azriel!albian@gmail.com",
            "abc@gmail.com",  # Kurang dari 6 karakter
            ".leadingdot@gmail.com",  # Titik di awal
            "trailingdot.@gmail.com",  # Titik di akhir
            "double..dot@gmail.com",  # Titik berulang
        ]
        for em in invalid_gmail:
            with self.assertRaises(ValidationError, msg=f"Should reject: {em}"):
                UserRegisterRequest(full_name="User", email=em, password="Password123!")
