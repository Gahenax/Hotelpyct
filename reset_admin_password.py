import sqlite3
from passlib.context import CryptContext

# Config context
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

def reset_admin():
    db_path = "judicial_archive.db"
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    email = "admin@gahenax.com"
    new_password = "admin123"
    hashed_pw = pwd_context.hash(new_password)

    # Check if admin exists
    cursor.execute("SELECT id, name FROM hotel_guests WHERE email = ?", (email,))
    user = cursor.fetchone()

    if user:
        print(f"User found: {user[1]} (ID: {user[0]})")
        # Update password
        cursor.execute("UPDATE hotel_guests SET password_hash = ? WHERE email = ?", (hashed_pw, email))
        conn.commit()
        print(f"\n[SUCCESS] Password for '{email}' has been reset to: '{new_password}'")
    else:
        print(f"User '{email}' NOT FOUND. Creating new admin...")
        # Create admin
        cursor.execute("""
            INSERT INTO hotel_guests (email, name, role, password_hash)
            VALUES (?, ?, ?, ?)
        """, (email, "Admin Recovery", "admin", hashed_pw))
        conn.commit()
        print(f"\n[SUCCESS] New Admin created.")
        print(f"Email: {email}")
        print(f"Password: {new_password}")

    conn.close()

if __name__ == "__main__":
    reset_admin()
