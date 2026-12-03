import os
from flask import Flask, render_template_string, request, redirect, url_for, flash
import sqlite3
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = "bca_project_secret"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "pharmacy_web.db")

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS medicines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            batch_no TEXT NOT NULL,
            expiry_date TEXT NOT NULL,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            bill_id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            med_name TEXT NOT NULL,
            qty_sold INTEGER NOT NULL,
            total_amount REAL NOT NULL,
            sale_time TEXT NOT NULL
        )
    """)
    cursor.execute("SELECT COUNT(*) FROM medicines")
    if cursor.fetchone()[0] == 0:
        today = datetime.now()
        sample_data = [
            ("Paracetamol 650mg", "B-101", (today + timedelta(days=180)).strftime("%Y-%m-%d"), 30.0, 50),
            ("Azithromycin 500mg", "B-205", (today + timedelta(days=15)).strftime("%Y-%m-%d"), 120.0, 20),
            ("Cough Syrup 100ml", "B-309", (today - timedelta(days=10)).strftime("%Y-%m-%d"), 85.0, 12),
            ("Vitamin D3 Capsules", "B-412", (today + timedelta(days=90)).strftime("%Y-%m-%d"), 150.0, 4)
        ]
        cursor.executemany(
            "INSERT INTO medicines (name, batch_no, expiry_date, price, quantity) VALUES (?, ?, ?, ?, ?)",
            sample_data
        )
    conn.commit()
    conn.close()

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MedTrack Pro | Smart Pharmacy & Billing System</title>
    <style>
        * { box-sizing: border-box; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
        body { background: #f1f5f9; margin: 0; color: #1e293b; }
        
        /* Navbar */
        .navbar { background: linear-gradient(135deg, #0f172a, #1e3a8a); color: white; padding: 16px 32px; display: flex; justify-content: space-between; align-items: center; box-shadow: 0 2px 10px rgba(0,0,0,0.15); }
        .navbar h1 { margin: 0; font-size: 20px; letter-spacing: 0.3px; }
        .navbar span { font-size: 12px; background: rgba(255,255,255,0.15); padding: 5px 12px; border-radius: 20px; font-weight: 600; }
        
        .container { max-width: 1360px; margin: 24px auto; padding: 0 20px; }
        
        /* Summary Cards */
        .stats-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 24px; }
        .stat-card { background: white; padding: 18px 20px; border-radius: 10px; box-shadow: 0 2px 6px rgba(0,0,0,0.04); border-left: 5px solid #2563eb; }
        .stat-card.danger { border-left-color: #dc2626; }
        .stat-card.warning { border-left-color: #f59e0b; }
        .stat-card.green { border-left-color: #16a34a; }
        .stat-card small { font-size: 12px; color: #64748b; text-transform: uppercase; font-weight: 700; display: block; }
        .stat-card h2 { margin: 6px 0 0; font-size: 26px; }

        /* Alerts */
        .alert { padding: 12px 16px; border-radius: 8px; margin-bottom: 20px; font-weight: 600; font-size: 14px; }
        .alert-success { background: #dcfce7; color: #166534; border: 1px solid #86efac; }
        .alert-error { background: #fee2e2; color: #991b1b; border: 1px solid #fca5a5; }

        /* Two-Column Grid */
        .main-grid { display: grid; grid-template-columns: 320px 1fr; gap: 22px; align-items: start; }
        @media (max-width: 1050px) { .main-grid { grid-template-columns: 1fr; } .stats-grid { grid-template-columns: repeat(2, 1fr); } }

        .card { background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); margin-bottom: 22px; }
        .card-title { margin: 0 0 15px; font-size: 16px; font-weight: 700; padding-bottom: 10px; border-bottom: 1px solid #e2e8f0; display: flex; justify-content: space-between; align-items: center; }

        /* Forms */
        .form-group { margin-bottom: 12px; }
        .form-group label { display: block; font-size: 12px; font-weight: 700; margin-bottom: 4px; color: #475569; }
        .form-group input, .form-group select { width: 100%; padding: 8px 10px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 13px; background: #fff; }
        .form-group input:focus, .form-group select:focus { outline: none; border-color: #2563eb; }
        .btn { width: 100%; padding: 10px; border: none; border-radius: 6px; font-size: 13px; font-weight: 700; cursor: pointer; color: white; transition: 0.2s; }
        .btn-blue { background: #2563eb; }
        .btn-blue:hover { background: #1d4ed8; }
        .btn-green { background: #16a34a; }
        .btn-green:hover { background: #15803d; }

        /* Search Bar */
        .search-bar { display: flex; gap: 8px; margin-bottom: 14px; }
        .search-bar input { flex: 1; padding: 8px 12px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 13px; }
        .search-bar button { padding: 8px 16px; background: #0f172a; color: white; border: none; border-radius: 6px; font-size: 13px; font-weight: 600; cursor: pointer; }
        .search-bar a { padding: 8px 12px; background: #e2e8f0; color: #334155; text-decoration: none; border-radius: 6px; font-size: 13px; font-weight: 600; }

        /* Tables */
        .table-wrap { overflow-x: auto; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; }
        th { background: #f8fafc; color: #475569; font-weight: 700; text-transform: uppercase; font-size: 11px; letter-spacing: 0.4px; padding: 11px 10px; text-align: left; border-bottom: 2px solid #e2e8f0; white-space: nowrap; }
        td { padding: 10px; border-bottom: 1px solid #f1f5f9; vertical-align: middle; }
        tr:hover { background: #f8fafc; }

        /* Inline Update Controls */
        .update-form { display: inline-flex; align-items: center; gap: 6px; background: #f8fafc; padding: 5px 8px; border-radius: 6px; border: 1px solid #e2e8f0; }
        .update-form input[type="date"] { padding: 4px 6px; border: 1px solid #cbd5e1; border-radius: 4px; font-size: 12px; width: 122px; }
        .update-form input[type="number"] { padding: 4px 6px; border: 1px solid #cbd5e1; border-radius: 4px; font-size: 12px; text-align: center; }
        .mini-label { font-size: 11px; color: #64748b; font-weight: 700; }
        .btn-update { background: #7c3aed; color: white; border: none; padding: 5px 10px; border-radius: 4px; font-size: 12px; font-weight: 700; cursor: pointer; }
        .btn-update:hover { background: #6d28d9; }
        .btn-del { background: #fee2e2; color: #dc2626; text-decoration: none; padding: 5px 9px; border-radius: 4px; font-size: 12px; font-weight: 700; display: inline-block; }
        .btn-del:hover { background: #dc2626; color: white; }

        /* Status Badges */
        .badge { padding: 4px 9px; border-radius: 12px; font-size: 11px; font-weight: 700; white-space: nowrap; display: inline-block; }
        .badge-good { background: #dcfce7; color: #166534; }
        .badge-warn { background: #fef3c7; color: #92400e; }
        .badge-expired { background: #fee2e2; color: #991b1b; }
    </style>
</head>
<body>

    <div class="navbar">
        <h1>MedTrack Pro — Smart Pharmacy & Billing System</h1>
        <span>BCA 3rd Sem Live Project | Python + Flask + SQLite</span>
    </div>

    <div class="container">
        {% with messages = get_flashed_messages(with_categories=true) %}
          {% if messages %}
            {% for category, message in messages %}
              <div class="alert alert-{{ category }}">{{ message }}</div>
            {% endfor %}
          {% endif %}
        {% endwith %}

        <!-- Top Summary Cards -->
        <div class="stats-grid">
            <div class="stat-card">
                <small>Total Medicines</small>
                <h2>{{ stats.total }}</h2>
            </div>
            <div class="stat-card danger">
                <small>Expired (Blocked)</small>
                <h2 style="color:#dc2626;">{{ stats.expired }}</h2>
            </div>
            <div class="stat-card warning">
                <small>Low Stock (&le; 5)</small>
                <h2 style="color:#d97706;">{{ stats.low_stock }}</h2>
            </div>
            <div class="stat-card green">
                <small>Total Sales Revenue</small>
                <h2 style="color:#16a34a;">Rs. {{ "%.2f"|format(stats.revenue) }}</h2>
            </div>
        </div>

        <div class="main-grid">
            <!-- LEFT COLUMN: Forms -->
            <div>
                <!-- Customer Billing Form -->
                <div class="card" style="border-top: 4px solid #16a34a;">
                    <div class="card-title" style="color:#16a34a;">Customer Billing Counter</div>
                    <form action="/generate_bill" method="POST">
                        <div class="form-group">
                            <label>Customer Name</label>
                            <input type="text" name="customer_name" placeholder="e.g. Rahul Sharma" required>
                        </div>
                        <div class="form-group">
                            <label>Select Valid Medicine</label>
                            <select name="med_id" required>
                                {% for med in medicines %}
                                    {% if med.status != 'EXPIRED' and med.quantity > 0 %}
                                        <option value="{{ med.id }}">{{ med.name }} — Rs.{{ "%.2f"|format(med.price) }} (Stock: {{ med.quantity }})</option>
                                    {% endif %}
                                {% endfor %}
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Quantity to Sell</label>
                            <input type="number" name="sell_qty" min="1" value="1" required>
                        </div>
                        <button type="submit" class="btn btn-green">Generate Bill & Deduct Stock</button>
                    </form>
                </div>

                <!-- Add New Medicine Form -->
                <div class="card" style="border-top: 4px solid #2563eb;">
                    <div class="card-title" style="color:#2563eb;">Add New Medicine</div>
                    <form action="/add" method="POST">
                        <div class="form-group">
                            <label>Medicine Name</label>
                            <input type="text" name="name" placeholder="e.g. Dolo 650" required>
                        </div>
                        <div class="form-group">
                            <label>Batch Number</label>
                            <input type="text" name="batch_no" placeholder="e.g. B-502" required>
                        </div>
                        <div class="form-group">
                            <label>Expiry Date</label>
                            <input type="date" name="expiry_date" required>
                        </div>
                        <div class="form-group">
                            <label>Unit Price (Rs.)</label>
                            <input type="number" step="0.01" name="price" placeholder="e.g. 45.00" required>
                        </div>
                        <div class="form-group">
                            <label>Initial Stock Quantity</label>
                            <input type="number" name="quantity" placeholder="e.g. 30" required>
                        </div>
                        <button type="submit" class="btn btn-blue">Save to Inventory</button>
                    </form>
                </div>
            </div>

            <!-- RIGHT COLUMN: Tables -->
            <div>
                <!-- Live Inventory Table -->
                <div class="card" style="border-top: 4px solid #7c3aed;">
                    <div class="card-title">
                        <span>Live Medicine Inventory & Batch Updater</span>
                    </div>
                    <form class="search-bar" method="GET" action="/">
                        <input type="text" name="q" value="{{ search_query }}" placeholder="Search by medicine name or batch number...">
                        <button type="submit">Search</button>
                        {% if search_query %}<a href="/">Reset</a>{% endif %}
                    </form>

                    <div class="table-wrap">
                        <table>
                            <thead>
                                <tr>
                                    <th>Medicine & Batch</th>
                                    <th>Stock</th>
                                    <th>Status</th>
                                    <th>Update Batch (Expiry / Price / +Stock)</th>
                                    <th style="text-align:center;">Action</th>
                                </tr>
                            </thead>
                            <tbody>
                                {% for med in medicines %}
                                <tr>
                                    <td>
                                        <strong>{{ med.name }}</strong><br>
                                        <small style="color:#64748b;">Batch: {{ med.batch_no }}</small>
                                    </td>
                                    <td><strong style="font-size:15px;">{{ med.quantity }}</strong></td>
                                    <td>
                                        {% if med.status == 'EXPIRED' %}<span class="badge badge-expired">EXPIRED!</span>
                                        {% elif med.status == 'Expiring Soon' %}<span class="badge badge-warn">Expiring Soon</span>
                                        {% elif med.status == 'Low Stock' %}<span class="badge badge-warn">Low Stock</span>
                                        {% else %}<span class="badge badge-good">Good</span>{% endif %}
                                    </td>
                                    <td>
                                        <form class="update-form" action="/update_medicine/{{ med.id }}" method="POST">
                                            <span class="mini-label">Exp:</span>
                                            <input type="date" name="new_expiry" value="{{ med.expiry_date }}" required>
                                            <span class="mini-label">Rs.</span>
                                            <input type="number" step="0.01" name="new_price" value="{{ med.price }}" style="width:65px;" required>
                                            <span class="mini-label">+Qty:</span>
                                            <input type="number" name="add_qty" min="0" value="0" style="width:52px;" required>
                                            <button type="submit" class="btn-update">Update</button>
                                        </form>
                                    </td>
                                    <td style="text-align:center;">
                                        <a href="/delete/{{ med.id }}" class="btn-del" onclick="return confirm('Delete {{ med.name }}?')">Delete</a>
                                    </td>
                                </tr>
                                {% else %}
                                <tr><td colspan="5" style="text-align:center; color:#64748b; padding:20px;">No medicines found.</td></tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>
                </div>

                <!-- Recent Customer Bills Table -->
                <div class="card" style="border-top: 4px solid #0f172a;">
                    <div class="card-title">Recent Customer Bills (Sales History)</div>
                    <div class="table-wrap">
                        <table>
                            <thead>
                                <tr>
                                    <th>Bill #</th>
                                    <th>Customer Name</th>
                                    <th>Medicine</th>
                                    <th>Qty</th>
                                    <th>Total Bill</th>
                                    <th>Date & Time</th>
                                </tr>
                            </thead>
                            <tbody>
                                {% for sale in sales %}
                                <tr>
                                    <td><strong>#{{ sale.bill_id }}</strong></td>
                                    <td>{{ sale.customer_name }}</td>
                                    <td>{{ sale.med_name }}</td>
                                    <td>{{ sale.qty_sold }}</td>
                                    <td style="color:#16a34a; font-weight:700;">Rs. {{ "%.2f"|format(sale.total_amount) }}</td>
                                    <td style="color:#64748b;">{{ sale.sale_time }}</td>
                                </tr>
                                {% else %}
                                <tr><td colspan="6" style="text-align:center; color:#64748b; padding:20px;">No bills generated yet. Use the Billing Counter on the left!</td></tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>
                </div>
            </div>
        </div>
    </div>

</body>
</html>
"""

@app.route("/")
def index():
    search_query = request.args.get("q", "").strip()
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    if search_query:
        cursor.execute("SELECT * FROM medicines WHERE name LIKE ? OR batch_no LIKE ? ORDER BY expiry_date ASC", (f"%{search_query}%", f"%{search_query}%"))
    else:
        cursor.execute("SELECT * FROM medicines ORDER BY expiry_date ASC")
    rows = cursor.fetchall()

    cursor.execute("SELECT * FROM sales ORDER BY bill_id DESC LIMIT 10")
    sales = cursor.fetchall()

    cursor.execute("SELECT SUM(total_amount) FROM sales")
    total_rev = cursor.fetchone()[0] or 0.0
    conn.close()

    today = datetime.now()
    alert_limit = today + timedelta(days=30)
    medicines = []
    stats = {"total": len(rows), "expired": 0, "low_stock": 0, "revenue": total_rev}

    for row in rows:
        med = dict(row)
        exp_date = datetime.strptime(med["expiry_date"], "%Y-%m-%d")
        if exp_date < today:
            med["status"] = "EXPIRED"
            stats["expired"] += 1
        elif exp_date <= alert_limit:
            med["status"] = "Expiring Soon"
        elif med["quantity"] <= 5:
            med["status"] = "Low Stock"
            stats["low_stock"] += 1
        else:
            med["status"] = "Good"
        medicines.append(med)

    return render_template_string(HTML_TEMPLATE, medicines=medicines, sales=sales, stats=stats, search_query=search_query)

@app.route("/generate_bill", methods=["POST"])
def generate_bill():
    customer_name = request.form["customer_name"].strip()
    med_id = int(request.form["med_id"])
    sell_qty = int(request.form["sell_qty"])

    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM medicines WHERE id = ?", (med_id,))
    med = cursor.fetchone()

    if not med or sell_qty <= 0 or sell_qty > med["quantity"]:
        flash("Error: Invalid quantity ya stock kam hai!", "error")
    else:
        new_qty = med["quantity"] - sell_qty
        total_amount = sell_qty * med["price"]
        sale_time = datetime.now().strftime("%Y-%m-%d %H:%M")

        cursor.execute("UPDATE medicines SET quantity = ? WHERE id = ?", (new_qty, med_id))
        cursor.execute(
            "INSERT INTO sales (customer_name, med_name, qty_sold, total_amount, sale_time) VALUES (?, ?, ?, ?, ?)",
            (customer_name, med["name"], sell_qty, total_amount, sale_time)
        )
        conn.commit()
        flash(f"BILL GENERATED: Customer {customer_name} | {sell_qty} x {med['name']} = Rs. {total_amount:.2f}", "success")

    conn.close()
    return redirect(url_for("index"))

@app.route("/add", methods=["POST"])
def add_medicine():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO medicines (name, batch_no, expiry_date, price, quantity) VALUES (?, ?, ?, ?, ?)",
        (request.form["name"], request.form["batch_no"], request.form["expiry_date"], float(request.form["price"]), int(request.form["quantity"]))
    )
    conn.commit()
    conn.close()
    flash("Medicine successfully added to inventory!", "success")
    return redirect(url_for("index"))

@app.route("/update_medicine/<int:med_id>", methods=["POST"])
def update_medicine(med_id):
    new_expiry = request.form["new_expiry"]
    new_price = float(request.form["new_price"])
    add_qty = int(request.form["add_qty"])

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE medicines SET expiry_date = ?, price = ?, quantity = quantity + ? WHERE id = ?",
        (new_expiry, new_price, add_qty, med_id)
    )
    conn.commit()
    conn.close()
    flash(f"Updated! Expiry: {new_expiry}, Price: Rs. {new_price:.2f}, Added Stock: +{add_qty}", "success")
    return redirect(url_for("index"))

@app.route("/delete/<int:med_id>")
def delete_medicine(med_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM medicines WHERE id = ?", (med_id,))
    conn.commit()
    conn.close()
    flash("Medicine record deleted!", "success")
    return redirect(url_for("index"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
