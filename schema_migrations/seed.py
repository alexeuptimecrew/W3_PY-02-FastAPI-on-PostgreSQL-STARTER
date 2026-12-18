import sqlite3

db = sqlite3.connect("shop.db")
db.execute("INSERT INTO orders (customer_email, status, total) VALUES ('ana@example.com', 'new', 19.00)")
db.commit()
print("seeded 1 order: total 19.00")
