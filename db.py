import sqlite3
from contextlib import contextmanager

class Database:
    def __init__(self, path="fintrack.db"):
        self.path = path
        with self.connect() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS categories(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), name TEXT NOT NULL, UNIQUE(user_id,name), UNIQUE(id,user_id));
            CREATE TABLE IF NOT EXISTS transactions(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), category_id INTEGER NOT NULL, kind TEXT CHECK(kind IN ('Income','Expense')), amount INTEGER CHECK(amount>0), day TEXT NOT NULL, description TEXT NOT NULL, FOREIGN KEY(category_id,user_id) REFERENCES categories(id,user_id));

            """)
            # Preserve existing IDs and category budgets when upgrading a local database.
            c.execute("BEGIN IMMEDIATE")
            columns = c.execute("PRAGMA table_info(budgets)").fetchall()
            legacy = any(row["name"] == "category_id" and row["notnull"] for row in columns)
            if legacy:
                c.execute("ALTER TABLE budgets RENAME TO budgets_legacy")
            c.execute("CREATE TABLE IF NOT EXISTS budgets(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id), category_id INTEGER, start TEXT NOT NULL, end TEXT NOT NULL, amount INTEGER CHECK(amount>0), UNIQUE(user_id,category_id,start,end), FOREIGN KEY(category_id,user_id) REFERENCES categories(id,user_id));")
            if legacy:
                c.execute("INSERT INTO budgets SELECT id,user_id,category_id,start,end,amount FROM budgets_legacy")
                c.execute("DROP TABLE budgets_legacy")
            c.execute("CREATE UNIQUE INDEX IF NOT EXISTS overall_period ON budgets(user_id,start,end) WHERE category_id IS NULL")
    @contextmanager
    def connect(self):
        c=sqlite3.connect(self.path)
        c.row_factory=sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        try:
            with c: yield c
        finally: c.close()
    def rows(self, sql, args=()):
        with self.connect() as c: return [dict(r) for r in c.execute(sql,args)]
    def write(self, sql, args=()):
        with self.connect() as c:
            r=c.execute(sql,args)
            return r.lastrowid, r.rowcount
