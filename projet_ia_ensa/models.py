"""
Initialisation de la base de données SQLite — Modèles User, Request, Log
Projet EDN · ENSA Beni Mellal · Pr. TOUIL 2024-2025
"""

import sqlite3

DB_PATH = 'database.db'


def init_db() -> None:
    """Crée les tables si elles n'existent pas encore."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            username  TEXT    NOT NULL UNIQUE,
            email     TEXT    NOT NULL UNIQUE,
            password  TEXT    NOT NULL,
            created_at TEXT   NOT NULL
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS requests (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    INTEGER NOT NULL,
            question   TEXT    NOT NULL,
            response   TEXT    NOT NULL,
            timestamp  TEXT    NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS logs (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id   INTEGER,
            action    TEXT    NOT NULL,
            detail    TEXT,
            timestamp TEXT    NOT NULL
        )
    ''')

    conn.commit()
    conn.close()


def get_db():
    """Retourne une connexion SQLite avec row_factory."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn
