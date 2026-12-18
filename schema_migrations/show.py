import sqlite3

for row in sqlite3.connect("shop.db").execute(
    "SELECT id, customer_email, total_amount, shipping_method FROM orders"
):
    print(row[0], row[1], f"{row[2]:.2f}", row[3])
