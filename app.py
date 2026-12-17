import os, csv, io
from datetime import date, datetime
from functools import wraps
from flask import Flask, request, redirect, url_for, session, render_template_string, Response, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-before-deploying")
db_url = os.environ.get("DATABASE_URL", "sqlite:///purchase_register.db")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

class Supplier(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    phone = db.Column(db.String(50), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Purchase(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    invoice_no = db.Column(db.String(80), nullable=False)
    purchase_date = db.Column(db.Date, nullable=False, default=date.today)
    supplier_id = db.Column(db.Integer, db.ForeignKey("supplier.id"), nullable=True)
    supplier = db.relationship("Supplier")
    payment_status = db.Column(db.String(20), default="Unpaid")
    remarks = db.Column(db.Text, default="")
    items = db.relationship("PurchaseItem", cascade="all, delete-orphan", backref="purchase")

class PurchaseItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    purchase_id = db.Column(db.Integer, db.ForeignKey("purchase.id"), nullable=False)
    item_name = db.Column(db.String(180), nullable=False)
    qty = db.Column(db.Float, nullable=False, default=1)
    unit_price = db.Column(db.Float, nullable=False, default=0)
    @property
    def total(self):
        return self.qty * self.unit_price

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

BASE = """
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Purchase Register | Sharif Surgimed Hospital</title>
<style>
:root{--navy:#12304a;--teal:#087e8b;--bg:#f3f6fa;--ink:#1b2b3a;--muted:#687989}
*{box-sizing:border-box}body{margin:0;background:var(--bg);font:15px Arial,sans-serif;color:var(--ink)}
header{background:linear-gradient(110deg,#12304a,#087e8b);color:white;padding:22px max(20px,calc((100% - 1120px)/2))}
header h1{margin:0;font-size:23px}header p{margin:6px 0 0;color:#d9edf0}
main{max-width:1120px;margin:24px auto;padding:0 16px}.bar{display:flex;gap:10px;align-items:center;justify-content:space-between;flex-wrap:wrap;margin-bottom:18px}
nav{display:flex;gap:8px;flex-wrap:wrap}a.btn,button{border:0;border-radius:8px;padding:10px 14px;background:var(--teal);color:white;text-decoration:none;cursor:pointer;font-weight:600}a.secondary{background:#e3edf2;color:var(--navy)}
.card{background:white;border-radius:13px;padding:20px;margin:14px 0;box-shadow:0 3px 16px #17344d0c}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}.stat{background:white;border-radius:12px;padding:17px;box-shadow:0 3px 16px #17344d0c}.stat small{color:var(--muted)}.stat strong{display:block;font-size:23px;margin-top:8px}
form.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px}label{display:block;font-weight:600;font-size:13px;margin-bottom:6px}input,select,textarea{width:100%;padding:11px;border:1px solid #d6e0e8;border-radius:8px;background:#fff;font:inherit}textarea{min-height:70px}
table{width:100%;border-collapse:collapse;background:white}th,td{text-align:left;padding:11px;border-bottom:1px solid #e8eef2}th{background:#f5f8fa;color:#536575;font-size:13px} .tablewrap{overflow:auto}
.itemrow{display:grid;grid-template-columns:2fr 1fr 1fr auto;gap:8px;margin:8px 0}.danger{background:#b43b46}.muted{color:var(--muted)}.right{text-align:right}.flash{padding:10px;background:#fff2d7;border-radius:8px;margin:10px 0}
@media(max-width:620px){.itemrow{grid-template-columns:1fr 1fr}.itemrow input:first-child{grid-column:span 2}}
</style></head><body><header><h1>Sharif Surgimed Hospital</h1><p>Online Purchase Register</p></header><main>
{% with messages=get_flashed_messages() %}{% for m in messages %}<div class="flash">{{m}}</div>{% endfor %}{% endwith %}
{{content|safe}}
</main></body></html>
"""

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = os.environ.get("ADMIN_USERNAME", "admin")
        password = os.environ.get("ADMIN_PASSWORD")
        if not password:
            flash("Hosting setup incomplete: ADMIN_PASSWORD has not been configured.")
        elif request.form.get("username") == username and check_password_hash(generate_password_hash(password), request.form.get("password","")):
            session["logged_in"] = True
            return redirect(url_for("home"))
        else:
            flash("Username or password is incorrect.")
    body = """<div class="card" style="max-width:420px;margin:45px auto"><h2>Admin Login</h2><form method="post"><label>Username</label><input name="username" required autocomplete="username"><br><br><label>Password</label><input type="password" name="password" required autocomplete="current-password"><br><br><button>Login</button></form><p class="muted">Only the authorized administrator should access this register.</p></div>"""
    return render_template_string(BASE, content=body)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
@login_required
def home():
    purchases = Purchase.query.order_by(Purchase.purchase_date.desc(), Purchase.id.desc()).all()
    total = sum(i.total for p in purchases for i in p.items)
    unpaid = sum(sum(i.total for i in p.items) for p in purchases if p.payment_status == "Unpaid")
    rows = ""
    for p in purchases:
        amount = sum(i.total for i in p.items)
        rows += f'<tr><td>{p.purchase_date:%d-%m-%Y}</td><td>{p.invoice_no}</td><td>{p.supplier.name if p.supplier else "—"}</td><td>{len(p.items)}</td><td>Rs. {amount:,.2f}</td><td>{p.payment_status}</td></tr>'
    body = f"""<div class="bar"><div><h2 style="margin:0">Purchase Dashboard</h2><span class="muted">Manage invoices and supplier records</span></div><nav><a class="btn" href="/new">+ New Purchase</a><a class="btn secondary" href="/suppliers">Suppliers</a><a class="btn secondary" href="/export">Export Excel/CSV</a><a class="btn secondary" href="/logout">Logout</a></nav></div>
<div class="stats"><div class="stat"><small>Total invoices</small><strong>{len(purchases)}</strong></div><div class="stat"><small>Total purchases</small><strong>Rs. {total:,.2f}</strong></div><div class="stat"><small>Unpaid amount</small><strong>Rs. {unpaid:,.2f}</strong></div></div>
<div class="card"><h3>Recent Purchases</h3><div class="tablewrap"><table><tr><th>Date</th><th>Invoice</th><th>Supplier</th><th>Items</th><th>Total</th><th>Status</th></tr>{rows or '<tr><td colspan="6">No purchases recorded yet.</td></tr>'}</table></div></div>"""
    return render_template_string(BASE, content=body)

@app.route("/suppliers", methods=["GET","POST"])
@login_required
def suppliers():
    if request.method == "POST":
        name = request.form.get("name","").strip()
        if name:
            db.session.add(Supplier(name=name, phone=request.form.get("phone","").strip()))
            db.session.commit()
            flash("Supplier added.")
        return redirect(url_for("suppliers"))
    rows = "".join(f"<tr><td>{s.name}</td><td>{s.phone}</td></tr>" for s in Supplier.query.order_by(Supplier.name).all())
    body = f"""<div class="bar"><h2>Suppliers</h2><a class="btn secondary" href="/">Dashboard</a></div><div class="card"><form class="grid" method="post"><div><label>Supplier Name</label><input name="name" required></div><div><label>Phone</label><input name="phone"></div><div style="align-self:end"><button>Add Supplier</button></div></form></div><div class="card tablewrap"><table><tr><th>Supplier</th><th>Phone</th></tr>{rows or '<tr><td colspan="2">No suppliers added.</td></tr>'}</table></div>"""
    return render_template_string(BASE, content=body)

@app.route("/new", methods=["GET","POST"])
@login_required
def new_purchase():
    if request.method == "POST":
        names=request.form.getlist("item_name[]"); qtys=request.form.getlist("qty[]"); prices=request.form.getlist("unit_price[]")
        valid=[]
        for n,q,p in zip(names,qtys,prices):
            try:
                qv,pv=float(q),float(p)
                if n.strip() and qv>0 and pv>=0: valid.append((n.strip(),qv,pv))
            except ValueError: pass
        if not valid:
            flash("Please add at least one valid item.")
            return redirect(url_for("new_purchase"))
        purchase=Purchase(invoice_no=request.form.get("invoice_no","").strip(),purchase_date=date.fromisoformat(request.form.get("purchase_date")),supplier_id=int(request.form["supplier_id"]) if request.form.get("supplier_id") else None,payment_status=request.form.get("payment_status","Unpaid"),remarks=request.form.get("remarks",""))
        for n,q,p in valid: purchase.items.append(PurchaseItem(item_name=n,qty=q,unit_price=p))
        db.session.add(purchase); db.session.commit(); flash("Purchase invoice saved.")
        return redirect(url_for("home"))
    options="".join(f'<option value="{s.id}">{s.name}</option>' for s in Supplier.query.order_by(Supplier.name).all())
    body=f"""<div class="bar"><h2>New Purchase Invoice</h2><a class="btn secondary" href="/">Dashboard</a></div><div class="card"><form method="post" id="purchaseForm"><div class="grid"><div><label>Purchase Date</label><input type="date" name="purchase_date" value="{date.today().isoformat()}" required></div><div><label>Invoice / Bill No.</label><input name="invoice_no" required></div><div><label>Supplier</label><select name="supplier_id"><option value="">Select supplier (optional)</option>{options}</select></div><div><label>Payment Status</label><select name="payment_status"><option>Unpaid</option><option>Paid</option></select></div></div><h3>Invoice Items</h3><div id="items"><div class="itemrow"><input name="item_name[]" placeholder="Item name" required><input name="qty[]" type="number" step="0.01" min="0.01" placeholder="Quantity" required oninput="calc()"><input name="unit_price[]" type="number" step="0.01" min="0" placeholder="Unit price (Rs.)" required oninput="calc()"><button type="button" class="danger" onclick="this.parentElement.remove();calc()">×</button></div></div><button type="button" class="secondary" onclick="addItem()">+ Add Item</button><h3 id="total">Invoice Total: Rs. 0.00</h3><label>Remarks</label><textarea name="remarks"></textarea><br><br><button type="submit">Save Purchase</button></form></div>
<script>function addItem(){{let d=document.createElement('div');d.className='itemrow';d.innerHTML='<input name="item_name[]" placeholder="Item name" required><input name="qty[]" type="number" step="0.01" min="0.01" placeholder="Quantity" required oninput="calc()"><input name="unit_price[]" type="number" step="0.01" min="0" placeholder="Unit price (Rs.)" required oninput="calc()"><button type="button" class="danger" onclick="this.parentElement.remove();calc()">×</button>';document.getElementById('items').appendChild(d)}}function calc(){{let t=0;document.querySelectorAll('.itemrow').forEach(r=>{{let q=parseFloat(r.querySelector('[name="qty[]"]').value)||0,p=parseFloat(r.querySelector('[name="unit_price[]"]').value)||0;t+=q*p}});document.getElementById('total').textContent='Invoice Total: Rs. '+t.toLocaleString('en-PK',{{minimumFractionDigits:2}})}};</script>"""
    return render_template_string(BASE, content=body)

@app.route("/export")
@login_required
def export():
    out=io.StringIO(); w=csv.writer(out); w.writerow(["Date","Invoice No","Supplier","Item","Quantity","Unit Price","Line Total","Payment Status","Remarks"])
    for p in Purchase.query.order_by(Purchase.purchase_date).all():
        for i in p.items: w.writerow([p.purchase_date.isoformat(),p.invoice_no,p.supplier.name if p.supplier else "",i.item_name,i.qty,i.unit_price,i.total,p.payment_status,p.remarks])
    return Response("\ufeff"+out.getvalue(), mimetype="text/csv", headers={"Content-Disposition":"attachment; filename=purchase_register.csv"})

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
