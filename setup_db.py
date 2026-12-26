import sqlite3

def init_db():
    import os
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lending.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            category TEXT DEFAULT 'Other',
            borrower TEXT NOT NULL,
            date_lent TEXT NOT NULL,
            return_date TEXT,
            notes TEXT,
            status TEXT DEFAULT 'Lent'
        )
    """)
    columns = {row[1] for row in cursor.execute("PRAGMA table_info(items)").fetchall()}
    migrations = {
        "category": "ALTER TABLE items ADD COLUMN category TEXT DEFAULT 'Other'",
        "notes": "ALTER TABLE items ADD COLUMN notes TEXT",
        "return_date": "ALTER TABLE items ADD COLUMN return_date TEXT",
    }
    for column, statement in migrations.items():
        if column not in columns:
            cursor.execute(statement)
    conn.commit()
    conn.close()
    print("Database upgraded successfully.")

if __name__ == "__main__":
    init_db()