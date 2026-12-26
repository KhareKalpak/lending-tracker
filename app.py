import os
import io
import csv
import sqlite3
from datetime import date
from flask import Flask, render_template, request, redirect, url_for, flash, Response
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key")
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lending.db")
CATEGORIES = ["Electronics", "Books", "Tools", "Accessories", "Other"]


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    conn.execute("""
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

    columns = {row["name"] for row in conn.execute("PRAGMA table_info(items)").fetchall()}
    migrations = {
        "category": "ALTER TABLE items ADD COLUMN category TEXT DEFAULT 'Other'",
        "notes": "ALTER TABLE items ADD COLUMN notes TEXT",
        "return_date": "ALTER TABLE items ADD COLUMN return_date TEXT",
    }
    for column, statement in migrations.items():
        if column not in columns:
            conn.execute(statement)

    conn.commit()
    return conn


@app.route("/")
def index():
    status_filter = request.args.get("status", "All")
    category_filter = request.args.get("category", "All")
    search_query = request.args.get("q", "").strip()
    today_str = date.today().isoformat()

    conn = get_db_connection()

    query = "SELECT * FROM items WHERE 1=1"
    params = []

    if status_filter in ("Lent", "Returned"):
        query += " AND status = ?"
        params.append(status_filter)
    elif status_filter == "Overdue":
        query += " AND status = 'Lent' AND return_date IS NOT NULL AND return_date < ?"
        params.append(today_str)

    if category_filter in CATEGORIES:
        query += " AND category = ?"
        params.append(category_filter)

    if search_query:
        query += " AND (item_name LIKE ? OR borrower LIKE ?)"
        like_term = f"%{search_query}%"
        params.extend([like_term, like_term])

    query += " ORDER BY id DESC"
    items = conn.execute(query, params).fetchall()

    # Dashboard Stats + Overdue Count
    stats = conn.execute("""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN status = 'Lent' THEN 1 ELSE 0 END) AS active,
            SUM(CASE WHEN status = 'Returned' THEN 1 ELSE 0 END) AS returned,
            SUM(CASE WHEN status = 'Lent' AND return_date IS NOT NULL AND return_date < ? THEN 1 ELSE 0 END) AS overdue
        FROM items
    """, (today_str,)).fetchone()

    # Module 3: Borrower Analytics (Top Borrowers currently holding items)
    borrowers = conn.execute("""
        SELECT borrower, COUNT(*) AS active_count
        FROM items
        WHERE status = 'Lent'
        GROUP BY borrower
        ORDER BY active_count DESC
        LIMIT 5
    """).fetchall()

    conn.close()

    return render_template(
        "index.html",
        items=items,
        stats=stats,
        borrowers=borrowers,
        categories=CATEGORIES,
        status_filter=status_filter,
        category_filter=category_filter,
        search_query=search_query,
        today=today_str,
    )


@app.route("/add", methods=["POST"])
def add_item():
    item_name = request.form.get("item_name", "").strip()
    category = request.form.get("category", "Other").strip()
    borrower = request.form.get("borrower", "").strip()
    date_lent = request.form.get("date_lent", "").strip() or date.today().isoformat()
    return_date = request.form.get("return_date", "").strip() or None
    notes = request.form.get("notes", "").strip() or None

    if not item_name or not borrower:
        flash("Item name and borrower are required.", "error")
        return redirect(url_for("index", _anchor="tracker"))

    conn = get_db_connection()
    conn.execute(
        """INSERT INTO items (item_name, category, borrower, date_lent, return_date, notes, status)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (item_name, category, borrower, date_lent, return_date, notes, "Lent"),
    )
    conn.commit()
    conn.close()
    flash(f'Added "{item_name}" ({category}) lent to {borrower}.', "success")
    return redirect(url_for("index", _anchor="tracker"))


@app.route("/toggle/<int:item_id>", methods=["POST"])
def toggle_status(item_id):
    conn = get_db_connection()
    item = conn.execute("SELECT status, item_name FROM items WHERE id = ?", (item_id,)).fetchone()
    if item:
        new_status = "Returned" if item["status"] == "Lent" else "Lent"
        conn.execute("UPDATE items SET status = ? WHERE id = ?", (new_status, item_id))
        conn.commit()
        flash(f'"{item["item_name"]}" marked as {new_status}.', "success")
    conn.close()
    return redirect(url_for("index", _anchor="tracker"))


@app.route("/delete/<int:item_id>", methods=["POST"])
def delete_item(item_id):
    conn = get_db_connection()
    item = conn.execute("SELECT item_name FROM items WHERE id = ?", (item_id,)).fetchone()
    if item:
        conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
        conn.commit()
        flash(f'Deleted "{item["item_name"]}".', "success")
    conn.close()
    return redirect(url_for("index", _anchor="tracker"))


@app.route("/export")
def export_csv():
    conn = get_db_connection()
    items = conn.execute("SELECT id, item_name, category, borrower, date_lent, return_date, status, notes FROM items ORDER BY id DESC").fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Item Name", "Category", "Borrower", "Date Lent", "Expected Return", "Status", "Notes"])
    for row in items:
        writer.writerow([row["id"], row["item_name"], row["category"], row["borrower"], row["date_lent"], row["return_date"] or "", row["status"], row["notes"] or ""])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=lendly_records.csv"},
    )


if __name__ == "__main__":
    app.run(debug=True)