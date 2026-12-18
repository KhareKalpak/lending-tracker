import sqlite3

def init_db():
    conn = sqlite3.connect("lending.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            borrower TEXT NOT NULL,
            date_lent TEXT NOT NULL,
            status TEXT DEFAULT 'Lent'
        )
    """)
    conn.commit()
    conn.close()
    print("Database initialized successfully.")

if __name__ == "__main__":
    init_db()