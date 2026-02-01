"""Password generator utility."""

import random
import string


def generate_password(length=12, use_uppercase=True, use_numbers=True, use_special_chars=True):
    """Return a random password.

    Simple, student-friendly implementation.
    """
    characters = string.ascii_lowercase
    if use_uppercase:
        characters += string.ascii_uppercase
    if use_numbers:
        characters += string.digits
    if use_special_chars:
        characters += "!@#$%^&*()-+"

    return ''.join(random.choice(characters) for _ in range(length))