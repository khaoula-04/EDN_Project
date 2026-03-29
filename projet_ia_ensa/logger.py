"""
Module de journalisation horodatée — Traçabilité des actions
Projet EDN · ENSA Beni Mellal · Pr. TOUIL 2024-2025
"""

import sqlite3
import datetime


DB_PATH = 'database.db'


def journaliser(user_id: int, action: str, detail: str = '') -> None:
    """
    Enregistre une action utilisateur avec horodatage dans la table logs.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            'INSERT INTO logs (user_id, action, detail, timestamp) VALUES (?, ?, ?, ?)',
            (user_id, action, detail, datetime.datetime.now().isoformat())
        )
        conn.commit()
    finally:
        conn.close()
