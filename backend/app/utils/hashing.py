# Storing plain passwords in the database is dangerous.

# If someone gets unauthorized access to your database, ALL user accounts would be exposed.

# Instead, we store only hashed versions, so even we cannot know the original passwords.

# Argon2 makes it almost impossible to crack.


from passlib.hash import argon2

def get_password_hash(password: str) -> str:
    """Hash password using Argon2"""
    return argon2.hash(password)

def verify_password(password: str, hashed_password: str) -> bool:
    """Verify password using Argon2"""
    return argon2.verify(password, hashed_password)
