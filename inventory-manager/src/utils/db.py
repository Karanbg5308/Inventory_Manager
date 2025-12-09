import sqlite3
from datetime import datetime
import hashlib
import uuid

DB_NAME = "inventory.db"

class InventoryDB:
    def __init__(self):
        self.conn = sqlite3.connect(DB_NAME)
        self.create_table()
        self.create_transactions_table()
        self.create_sale_items_table()
        self._run_migrations()

    def create_table(self):
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS inventory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    price REAL NOT NULL
                )
            """)

    def create_transactions_table(self):
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    transaction_uuid TEXT UNIQUE NOT NULL,
                    customer_name TEXT,
                    payment_method TEXT,
                    sale_time TEXT NOT NULL
                )
            """)

    def create_sale_items_table(self):
        with self.conn:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS sale_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    transaction_uuid TEXT NOT NULL,
                    item_id INTEGER,
                    item_name_override TEXT,
                    quantity INTEGER NOT NULL,
                    price REAL NOT NULL,
                    FOREIGN KEY(transaction_uuid) REFERENCES transactions(transaction_uuid) ON DELETE CASCADE
                )
            """)

    def _run_migrations(self):
        """Applies database schema changes."""
        with self.conn:
            cursor = self.conn.cursor()
            # This is a simple migration check. If the old 'sales' table exists, we drop it.
            # This is suitable for development but would need a more complex data migration strategy for a production app.
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sales'")
            if cursor.fetchone():
                cursor.execute("DROP TABLE sales")
                self.create_transactions_table()
                self.create_sale_items_table()

            cursor.execute("PRAGMA table_info(sale_items)")
            columns = [info[1] for info in cursor.fetchall()]
            if 'item_name_override' not in columns:
                cursor.execute("PRAGMA foreign_keys=off")
                cursor.execute("ALTER TABLE sale_items RENAME TO _sale_items_old")
                self.create_sale_items_table()
                cursor.execute("INSERT INTO sale_items (id, transaction_uuid, item_id, quantity, price) SELECT id, transaction_id, item_id, quantity, price FROM _sale_items_old")
                cursor.execute("DROP TABLE _sale_items_old")
                cursor.execute("PRAGMA foreign_keys=on")

    def verify_user(self, username, password):
        """Verifies a user's credentials."""
        # Hardcoded admin credentials
        return username == "admin" and password == "admin123"

    def add_item(self, name, quantity, price):
        with self.conn:
            self.conn.execute(
                "INSERT INTO inventory (name, quantity, price) VALUES (?, ?, ?)",
                (name, quantity, price)
            )

    def update_item(self, item_id, quantity, price):
        with self.conn:
            self.conn.execute(
                "UPDATE inventory SET quantity=?, price=? WHERE id=?",
                (quantity, price, item_id)
            )

    def delete_item(self, item_id):
        with self.conn:
            self.conn.execute("DELETE FROM inventory WHERE id=?", (item_id,))

    def get_all_items(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT id, name, quantity, price FROM inventory")
        return cursor.fetchall()

    def record_transaction(self, customer_name, items, payment_method):
        # items: list of (item_id, quantity, price)
        transaction_uuid = str(uuid.uuid4())
        sale_time = datetime.now().isoformat()
        with self.conn:
            # 1. Create a record in the main transactions table
            cursor = self.conn.execute(
                "INSERT INTO transactions (transaction_uuid, customer_name, payment_method, sale_time) VALUES (?, ?, ?, ?)",
                (transaction_uuid, customer_name, payment_method, sale_time)
            )
            transaction_id = cursor.lastrowid # This is the new auto-incrementing Sale ID
            # 2. Add each item to the sale_items table
            for item_id, quantity, price in items:
                self.conn.execute(
                    "INSERT INTO sale_items (transaction_uuid, item_id, item_name_override, quantity, price) VALUES (?, ?, ?, ?, ?)",
                    (transaction_uuid, item_id if isinstance(item_id, int) else None, item_id if isinstance(item_id, str) else None, quantity, price)
                )
                # Only decrement stock for items that are actually in the inventory
                if isinstance(item_id, int):
                    self.conn.execute(
                        "UPDATE inventory SET quantity = quantity - ? WHERE id = ?",
                        (quantity, item_id)
                    )
        return transaction_id

    def delete_sale_transaction(self, transaction_id, restock=True):
        """Deletes a sale transaction and optionally restocks the items."""
        with self.conn:
            cursor = self.conn.cursor()
            # Get the UUID from the user-friendly ID
            cursor.execute("SELECT transaction_uuid FROM transactions WHERE id = ?", (transaction_id,))
            result = cursor.fetchone()
            if not result: return
            transaction_uuid = result[0]

            if restock:
                # First, get all items from the sale to restock them
                cursor.execute("SELECT item_id, quantity FROM sale_items WHERE transaction_uuid = ?", (transaction_uuid,))
                items_to_restock = cursor.fetchall()

                # Restock the items
                for item_id, quantity in items_to_restock:
                    # Only restock items that were actually in the inventory
                    if item_id is not None:
                        cursor.execute("UPDATE inventory SET quantity = quantity + ? WHERE id = ?", (quantity, item_id))

            # Then, delete the sale records
            # The ON DELETE CASCADE will automatically delete from sale_items
            cursor.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))

    def get_sales_transactions(self):
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT t.id, t.customer_name, t.sale_time, t.payment_method, SUM(si.quantity * si.price) as total, t.transaction_uuid
            FROM transactions t
            JOIN sale_items si ON t.transaction_uuid = si.transaction_uuid
            GROUP BY t.id, t.customer_name, t.sale_time, t.payment_method
            ORDER BY sale_time DESC
        """)
        return cursor.fetchall()

    def get_sales_transactions_by_date(self, sale_date):
        """
        Fetches sales transactions for a specific date.
        sale_date should be in 'YYYY-MM-DD' format.
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT t.id, t.customer_name, t.sale_time, t.payment_method, SUM(si.quantity * si.price) as total, t.transaction_uuid
            FROM transactions t
            JOIN sale_items si ON t.transaction_uuid = si.transaction_uuid
            WHERE t.sale_time LIKE ?
            GROUP BY t.id, t.customer_name, t.sale_time, t.payment_method
            ORDER BY sale_time DESC
        """, (f"{sale_date}%",))
        return cursor.fetchall()

    def get_transaction_details(self, transaction_id):
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT COALESCE(i.name, si.item_name_override) as name, si.quantity, si.price, (si.quantity * si.price) as total
            FROM sale_items si
            LEFT JOIN inventory i ON si.item_id = i.id
            WHERE si.transaction_uuid = ?
        """, (transaction_id,))
        return cursor.fetchall()

    def get_todays_revenue(self):
        """Calculates the total revenue for the current day."""
        today_str = datetime.now().strftime("%Y-%m-%d")
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT SUM(si.quantity * si.price)
            FROM sale_items si
            JOIN transactions t ON si.transaction_uuid = t.transaction_uuid
            WHERE t.sale_time LIKE ?
        """, (f"{today_str}%",))
        result = cursor.fetchone()[0]
        return result if result is not None else 0

    def get_total_inventory_value(self):
        """Calculates the total value of all items in stock."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT SUM(quantity * price) FROM inventory")
        result = cursor.fetchone()[0]
        return result if result is not None else 0

    def get_low_stock_item_count(self, threshold=10):
        """Counts the number of items below a given stock threshold."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT COUNT(id) FROM inventory WHERE quantity < ?", (threshold,))
        result = cursor.fetchone()[0]
        return result if result is not None else 0

    def get_top_selling_items(self, limit=5):
        """Gets the top selling items by quantity sold."""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT i.name, SUM(si.quantity) as total_sold
            FROM sale_items si
            JOIN inventory i ON si.item_id = i.id
            GROUP BY i.name
            ORDER BY total_sold DESC
            LIMIT ?
        """, (limit,))
        return cursor.fetchall()

    def close(self):
        self.conn.close()