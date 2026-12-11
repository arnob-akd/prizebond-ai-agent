import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": os.getenv("DB_NAME", "prize_bond_db"),
}

BOND_LENGTH = 7


BANGLA_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def to_english_digits(text):
    return text.translate(BANGLA_DIGITS)


def clean_bond(text):
    text = to_english_digits(text.strip())

    if not (text.isascii() and text.isdigit()) or len(text) != BOND_LENGTH:
        raise ValueError(f"Bond number must be {BOND_LENGTH} digits, got: {text!r}")

    return text


def get_connection():
    if not DB_CONFIG["user"] or not DB_CONFIG["password"]:
        raise RuntimeError("DB_USER or DB_PASSWORD is missing in .env")

    return mysql.connector.connect(**DB_CONFIG)


def create_table():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bonds (
            id INT PRIMARY KEY AUTO_INCREMENT,
            bond_number VARCHAR(20) NOT NULL UNIQUE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS subscribers (
            chat_id BIGINT PRIMARY KEY,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    cursor.close()
    conn.close()


def add_bond(bond_number):
    bond_number = clean_bond(bond_number)

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "INSERT INTO bonds (bond_number) VALUES (%s)",
            (bond_number,)
        )
        conn.commit()
        return True
    except mysql.connector.IntegrityError:
        return False
    finally:
        cursor.close()
        conn.close()


def list_bonds():
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT bond_number FROM bonds ORDER BY id")
        rows = cursor.fetchall()
        return [row[0] for row in rows]
    finally:
        cursor.close()
        conn.close()


def delete_bond(bond_number):
    bond_number = to_english_digits(bond_number.strip())

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "DELETE FROM bonds WHERE bond_number = %s",
            (bond_number,)
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        cursor.close()
        conn.close()


def delete_all_bonds():
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("DELETE FROM bonds")
        conn.commit()
        return cursor.rowcount
    finally:
        cursor.close()
        conn.close()


def add_subscriber(chat_id):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "INSERT INTO subscribers (chat_id) VALUES (%s)",
            (chat_id,)
        )
        conn.commit()
        return True
    except mysql.connector.IntegrityError:
        return False
    finally:
        cursor.close()
        conn.close()


def remove_subscriber(chat_id):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "DELETE FROM subscribers WHERE chat_id = %s",
            (chat_id,)
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        cursor.close()
        conn.close()


def list_subscribers():
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT chat_id FROM subscribers ORDER BY created_at")
        rows = cursor.fetchall()
        return [row[0] for row in rows]
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    create_table()
    print("Tables ready!")