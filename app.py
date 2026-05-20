from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, date
import os

app = Flask(__name__)
app.secret_key = 'pharmacy_secret_key_for_dbms_project'

# Database Configuration
basedir = os.path.abspath(os.path.dirname(__name__))
db_dir = os.path.join(basedir, 'database')
if not os.path.exists(db_dir):
    os.makedirs(db_dir)
    
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(db_dir, 'pharmacy.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# --- Database Models ---

class Admin(db.Model):
    __tablename__ = 'admin'
    admin_id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)

class Medicine(db.Model):
    __tablename__ = 'medicines'
    medicine_id = db.Column(db.Integer, primary_key=True)
    medicine_name = db.Column(db.String(100), nullable=False)
    company = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    price = db.Column(db.Float, nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    expiry_date = db.Column(db.Date, nullable=False)

class Customer(db.Model):
    __tablename__ = 'customers'
    customer_id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    address = db.Column(db.String(200), nullable=False)
    # Relationship to Bills
    bills = db.relationship('Bill', backref='customer', lazy=True)

class Bill(db.Model):
    __tablename__ = 'bills'
    bill_id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.customer_id'), nullable=False)
    total_amount = db.Column(db.Float, nullable=False)
    bill_date = db.Column(db.DateTime, default=datetime.utcnow)
    # Relationship to Sales
    sales = db.relationship('Sale', backref='bill', lazy=True)

class Sale(db.Model):
    __tablename__ = 'sales'
    sale_id = db.Column(db.Integer, primary_key=True)
    medicine_id = db.Column(db.Integer, db.ForeignKey('medicines.medicine_id'), nullable=False)
    quantity_sold = db.Column(db.Integer, nullable=False)
    total_price = db.Column(db.Float, nullable=False)
    sale_date = db.Column(db.DateTime, default=datetime.utcnow)
    bill_id = db.Column(db.Integer, db.ForeignKey('bills.bill_id'), nullable=False)
    
    # Relationship to Medicine
    medicine = db.relationship('Medicine', backref='sales', lazy=True)


# --- Dummy Data Initialization ---
def init_db():
    with app.app_context():
        db.create_all()
        # Check if admin exists
        if not Admin.query.filter_by(username='admin').first():
            admin = Admin(username='admin', password='admin') # Plain text for beginner project
            db.session.add(admin)
            
            # Add some dummy medicines
            m1 = Medicine(medicine_name='Paracetamol 500mg', company='GSK', category='Tablet', price=20.0, quantity=500, expiry_date=date(2027, 5, 20))
            m2 = Medicine(medicine_name='Amoxicillin 250mg', company='Pfizer', category='Capsule', price=55.0, quantity=200, expiry_date=date(2025, 12, 10))
            m3 = Medicine(medicine_name='Cough Syrup', company='Sun Pharma', category='Syrup', price=120.0, quantity=50, expiry_date=date(2026, 1, 15))
            m4 = Medicine(medicine_name='Vitamin C', company='Cipla', category='Tablet', price=40.0, quantity=10, expiry_date=date(2026, 10, 5)) # Low stock example
            m5 = Medicine(medicine_name='Expired Meds', company='Dummy Co', category='Tablet', price=10.0, quantity=100, expiry_date=date(2023, 1, 1)) # Expired example
            
            db.session.add_all([m1, m2, m3, m4, m5])
            
            # Add dummy customer
            c1 = Customer(customer_name='John Doe', phone='9876543210', address='123 Main St, City')
            c2 = Customer(customer_name='Jane Smith', phone='1122334455', address='456 Oak Ave, Town')
            db.session.add_all([c1, c2])
            
            db.session.commit()

# --- Routes ---

# Helper decorator for login required
from functools import wraps
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            flash('Please log in to access this page.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


@app.route('/', methods=['GET', 'POST'])
def login():
    if 'logged_in' in session:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        admin = Admin.query.filter_by(username=username, password=password).first()
        if admin:
            session['logged_in'] = True
            session['username'] = admin.username
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    session.pop('username', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    total_medicines = Medicine.query.count()
    low_stock = Medicine.query.filter(Medicine.quantity < 20).count()
    total_customers = Customer.query.count()
    
    # Calculate total sales revenue
    sales = Sale.query.all()
    total_sales = sum([sale.total_price for sale in sales])
    
    recent_transactions = Bill.query.order_by(Bill.bill_date.desc()).limit(5).all()
    
    return render_template('dashboard.html', 
                           total_medicines=total_medicines,
                           low_stock=low_stock,
                           total_customers=total_customers,
                           total_sales=total_sales,
                           recent_transactions=recent_transactions)


# --- Medicine Routes ---

@app.route('/medicines')
@login_required
def medicines():
    search = request.args.get('search')
    if search:
        meds = Medicine.query.filter(Medicine.medicine_name.ilike(f'%{search}%')).all()
    else:
        meds = Medicine.query.all()
    return render_template('medicines.html', medicines=meds, today=date.today())

@app.route('/add_medicine', methods=['GET', 'POST'])
@login_required
def add_medicine():
    if request.method == 'POST':
        name = request.form['medicine_name']
        company = request.form['company']
        category = request.form['category']
        price = float(request.form['price'])
        quantity = int(request.form['quantity'])
        exp_date_str = request.form['expiry_date']
        
        try:
            exp_date = datetime.strptime(exp_date_str, '%Y-%m-%d').date()
            new_med = Medicine(medicine_name=name, company=company, category=category, 
                               price=price, quantity=quantity, expiry_date=exp_date)
            db.session.add(new_med)
            db.session.commit()
            flash('Medicine added successfully!', 'success')
            return redirect(url_for('medicines'))
        except Exception as e:
            flash(f'Error adding medicine: {str(e)}', 'danger')
            
    return render_template('add_medicine.html')

@app.route('/update_medicine/<int:id>', methods=['GET', 'POST'])
@login_required
def update_medicine(id):
    med = Medicine.query.get_or_404(id)
    if request.method == 'POST':
        med.medicine_name = request.form['medicine_name']
        med.company = request.form['company']
        med.category = request.form['category']
        med.price = float(request.form['price'])
        med.quantity = int(request.form['quantity'])
        exp_date_str = request.form['expiry_date']
        
        try:
            med.expiry_date = datetime.strptime(exp_date_str, '%Y-%m-%d').date()
            db.session.commit()
            flash('Medicine updated successfully!', 'success')
            return redirect(url_for('medicines'))
        except Exception as e:
            flash(f'Error updating medicine: {str(e)}', 'danger')
            
    return render_template('add_medicine.html', medicine=med)

@app.route('/delete_medicine/<int:id>')
@login_required
def delete_medicine(id):
    med = Medicine.query.get_or_404(id)
    try:
        db.session.delete(med)
        db.session.commit()
        flash('Medicine deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error deleting medicine: {str(e)}', 'danger')
    return redirect(url_for('medicines'))


# --- Customer Routes ---

@app.route('/customers')
@login_required
def customers():
    custs = Customer.query.all()
    return render_template('customers.html', customers=custs)

@app.route('/add_customer', methods=['POST'])
@login_required
def add_customer():
    name = request.form['customer_name']
    phone = request.form['phone']
    address = request.form['address']
    
    try:
        new_cust = Customer(customer_name=name, phone=phone, address=address)
        db.session.add(new_cust)
        db.session.commit()
        flash('Customer added successfully!', 'success')
    except Exception as e:
        flash(f'Error adding customer: {str(e)}', 'danger')
        
    return redirect(url_for('customers'))


# --- Billing & Sales Routes ---

@app.route('/billing', methods=['GET', 'POST'])
@login_required
def billing():
    if request.method == 'POST':
        customer_id = request.form.get('customer_id')
        medicine_ids = request.form.getlist('medicine_id[]')
        quantities = request.form.getlist('quantity[]')
        
        if not customer_id or not medicine_ids:
            flash('Please select a customer and at least one medicine.', 'danger')
            return redirect(url_for('billing'))
            
        try:
            # Create a new Bill
            new_bill = Bill(customer_id=customer_id, total_amount=0)
            db.session.add(new_bill)
            db.session.flush() # To get the bill_id
            
            total_amount = 0
            
            # Process each medicine in the bill
            for med_id, qty_str in zip(medicine_ids, quantities):
                if not med_id or not qty_str:
                    continue
                qty = int(qty_str)
                if qty <= 0:
                    continue
                    
                med = Medicine.query.get(med_id)
                if med.quantity < qty:
                    db.session.rollback()
                    flash(f'Insufficient stock for {med.medicine_name}. Available: {med.quantity}', 'danger')
                    return redirect(url_for('billing'))
                
                # Update stock
                med.quantity -= qty
                
                # Create Sale record
                item_total = med.price * qty
                total_amount += item_total
                
                sale = Sale(medicine_id=med.medicine_id, quantity_sold=qty, total_price=item_total, bill_id=new_bill.bill_id)
                db.session.add(sale)
            
            if total_amount == 0:
                db.session.rollback()
                flash('No valid items added to the bill.', 'danger')
                return redirect(url_for('billing'))
                
            new_bill.total_amount = total_amount
            db.session.commit()
            flash('Bill generated successfully!', 'success')
            return redirect(url_for('invoice', bill_id=new_bill.bill_id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error during billing: {str(e)}', 'danger')
            return redirect(url_for('billing'))
            
    customers = Customer.query.all()
    medicines = Medicine.query.filter(Medicine.quantity > 0).all()
    return render_template('billing.html', customers=customers, medicines=medicines)

@app.route('/invoice/<int:bill_id>')
@login_required
def invoice(bill_id):
    bill = Bill.query.get_or_404(bill_id)
    return render_template('invoice.html', bill=bill)

@app.route('/sales')
@login_required
def sales():
    all_sales = Sale.query.order_by(Sale.sale_date.desc()).all()
    return render_template('sales.html', sales=all_sales)

if __name__ == '__main__':
    # Initialize DB before running
    init_db()
    app.run(debug=True)
