# database.py
import sqlite3
from crypto import encrypt_data, decrypt_data
import os

DB_PATH = "passwords.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS passwords (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            service TEXT NOT NULL,          -- ключевое слово: github, bank
            encrypted_login BLOB NOT NULL,
            encrypted_password BLOB NOT NULL,
            salt_login BLOB NOT NULL,
            salt_password BLOB NOT NULL
        )
    ''')
    conn.commit()
    conn.close()


def add_password(user_id: int, service: str, login: str, password: str, master_password: str):
    encrypted_login, salt_login = encrypt_data(login, master_password)
    encrypted_password, salt_password = encrypt_data(password, master_password)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO passwords (user_id, service, encrypted_login, encrypted_password, salt_login, salt_password)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (user_id, service, encrypted_login, encrypted_password, salt_login, salt_password))
    conn.commit()
    conn.close()


def get_passwords_by_service(user_id: int, service: str, master_password: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT encrypted_login, encrypted_password, salt_login, salt_password
        FROM passwords
        WHERE user_id = ? AND service LIKE ?
    ''', (user_id, f"%{service}%"))
    rows = cursor.fetchall()
    conn.close()

    results = []
    for row in rows:
        try:
            login = decrypt_data(row[0], row[2], master_password)
            pwd = decrypt_data(row[1], row[3], master_password)
            results.append((login, pwd))
        except:
            continue  # неверный мастер-пароль
    return results


def get_all_services(user_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT DISTINCT service FROM passwords WHERE user_id = ?', (user_id,))
    services = [row[0] for row in cursor.fetchall()]
    conn.close()
    return services