"""SQLite helpers + demo seed data."""
import os, sqlite3
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.environ.get("DATA_DIR", os.path.join(ROOT, "data"))   # one SQLite file per shop + auth.db


def _connect(path):
    c = sqlite3.connect(path)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c


def shop_path(uid):
    return os.path.join(DATA_DIR, f"shop_{int(uid)}.db")


def db():
    from flask import session
    return _connect(shop_path(session["uid"]))      # every shopkeeper has a private ledger


def auth_db():
    return _connect(os.path.join(DATA_DIR, "auth.db"))


def query(sql, args=(), one=False):
    c = db()
    try:
        rows = [dict(r) for r in c.execute(sql, args).fetchall()]
    finally:
        c.close()
    return (rows[0] if rows else None) if one else rows


def execute(sql, args=()):
    c = db()
    try:
        cur = c.execute(sql, args)
        c.commit()
        return cur.lastrowid
    finally:
        c.close()


SEED = [  # days_ago, type, item, amount, customer
    (0, "sale", "Sugar", 650, None), (0, "sale", "Oil", 1200, None),
    (0, "expense", "Transport", 300, None), (0, "credit", "Groceries", 350, "Lakshmi"),
    (1, "sale", "Rice", 1800, None), (1, "sale", "Vegetables", 950, None),
    (1, "expense", "Electricity", 420, None), (1, "purchase", "Tomato stock", 600, None),
    (2, "sale", "Toor Dal", 1300, None), (2, "credit", "Groceries", 500, "Ravi"),
    (2, "sale", "Oil", 900, None), (2, "expense", "Tea & snacks", 150, None),
    (3, "sale", "Rice", 2200, None), (3, "purchase", "Rice stock", 1700, None),
    (3, "credit", "Vegetables", 400, "Suresh"),
    (4, "sale", "Vegetables", 1100, None), (4, "expense", "Shop rent", 3000, None),
    (4, "payment", "Payment received", 200, "Suresh"),
    (5, "sale", "Sugar", 750, None), (5, "sale", "Rice", 1600, None),
    (5, "credit", "Oil", 800, "Fatima"),
    (6, "sale", "Vegetables", 700, None), (6, "expense", "Transport", 250, None),
]
PRODUCTS = [("Rice", 50, "kg", 10), ("Toor Dal", 8, "kg", 10), ("Oil", 20, "L", 5),
            ("Sugar", 30, "kg", 10), ("Tomato", 4, "kg", 5)]


def init_shop(uid, demo=False):
    c = _connect(shop_path(uid))
    c.executescript(open(os.path.join(ROOT, "database", "schema.sql"), encoding="utf-8").read())
    if demo and c.execute("SELECT COUNT(*) FROM customers").fetchone()[0] == 0 and \
       c.execute("SELECT COUNT(*) FROM transactions").fetchone()[0] == 0:
        for n, p in [("Ravi", "9876500001"), ("Lakshmi", "9876500002"),
                     ("Suresh", "9876500003"), ("Fatima", "9876500004")]:
            c.execute("INSERT INTO customers(name,phone) VALUES(?,?)", (n, p))
        ids = {r["name"]: r["id"] for r in c.execute("SELECT id,name FROM customers")}
        today = date.today()
        for d, t, item, amt, cu in SEED:
            c.execute("INSERT INTO transactions(date,type,item,amount,customer_id) VALUES(?,?,?,?,?)",
                      ((today - timedelta(days=d)).isoformat(), t, item, amt, ids.get(cu)))
        c.executemany("INSERT INTO products(name,qty,unit,low_threshold) VALUES(?,?,?,?)", PRODUCTS)
        c.commit()
    c.close()


def init_db():
    from werkzeug.security import generate_password_hash
    os.makedirs(DATA_DIR, exist_ok=True)
    a = auth_db()
    a.execute("""CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
                 shop TEXT NOT NULL, phone TEXT NOT NULL UNIQUE, pin_hash TEXT NOT NULL)""")
    if a.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:       # demo shop: 9999900000 / 1234
        a.execute("INSERT INTO users(name,shop,phone,pin_hash) VALUES(?,?,?,?)",
                  ("Lakshmi Narayana", "Sri Lakshmi Kirana Store", "9999900000", generate_password_hash("1234")))
        a.commit()
    a.close()
    init_shop(1, demo=True)
