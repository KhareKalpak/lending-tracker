import sqlite3

def init_db():
    import os
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lending.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            item_name TEXT NOT NULL,
            category TEXT DEFAULT 'Other',
            borrower TEXT NOT NULL,
            date_lent TEXT NOT NULL,
            return_date TEXT,
            notes TEXT,
            status TEXT DEFAULT 'Lent',
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    conn.commit()
    conn.close()
    print("Database initialized with users and items tables.")

if __name__ == "__main__":
    init_db()