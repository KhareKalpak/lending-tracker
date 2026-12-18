import os
import sqlite3
from datetime import date
from flask import Flask, render_template, request, redirect, url_for, flash
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key")
DB_PATH = "lending.db"


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/")
def index():
    status_filter = request.args.get("status", "All")
    conn = get_db_connection()

    if status_filter in ("Lent", "Returned"):
        items = conn.execute(
            "SELECT * FROM items WHERE status = ? ORDER BY id DESC",
            (status_filter,),
        ).fetchall()
    else:
        items = conn.execute("SELECT * FROM items ORDER BY id DESC").fetchall()

    # Summary counts for the top cards
    stats = conn.execute("""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN status = 'Lent' THEN 1 ELSE 0 END) AS active,
            SUM(CASE WHEN status = 'Returned' THEN 1 ELSE 0 END) AS returned
        FROM items
    """).fetchone()
    conn.close()

    return render_template(
        "index.html",
        items=items,
        stats=stats,
        status_filter=status_filter,
        today=date.today().isoformat(),
    )


@app.route("/add", methods=["POST"])
def add_item():
    item_name = request.form.get("item_name", "").strip()
    borrower = request.form.get("borrower", "").strip()
    date_lent = request.form.get("date_lent", "").strip() or date.today().isoformat()
    return_date = request.form.get("return_date", "").strip() or None

    if not item_name or not borrower:
        flash("Item name and borrower are required.", "error")
        return redirect(url_for("index"))

    conn = get_db_connection()
    conn.execute(
        "INSERT INTO items (item_name, borrower, date_lent, return_date, status) VALUES (?, ?, ?, ?, ?)",
        (item_name, borrower, date_lent, return_date, "Lent"),
    )
    conn.commit()
    conn.close()
    flash(f'Added "{item_name}" lent to {borrower}.', "success")
    return redirect(url_for("index"))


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
    return redirect(url_for("index"))


@app.route("/delete/<int:item_id>", methods=["POST"])
def delete_item(item_id):
    conn = get_db_connection()
    item = conn.execute("SELECT item_name FROM items WHERE id = ?", (item_id,)).fetchone()
    if item:
        conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
        conn.commit()
        flash(f'Deleted "{item["item_name"]}".', "success")
    conn.close()
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)