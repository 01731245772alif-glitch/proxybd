from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
from functools import wraps
import hashlib, os, secrets

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///proxy.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# ─── Models ───────────────────────────────────────────────
class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True)
    password_hash = db.Column(db.String(128))

class ProxyConfig(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    host = db.Column(db.String(100))
    port = db.Column(db.Integer)
    username = db.Column(db.String(100))
    password = db.Column(db.String(100))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)

class Plan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    days = db.Column(db.Integer)
    price = db.Column(db.Float)
    active = db.Column(db.Boolean, default=True)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True)
    password_hash = db.Column(db.String(128))
    email = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    subscription_end = db.Column(db.DateTime, nullable=True)
    bandwidth_mb = db.Column(db.Float, default=0)

class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    plan_id = db.Column(db.Integer, db.ForeignKey('plan.id'))
    bkash_number = db.Column(db.String(20))
    transaction_id = db.Column(db.String(100))
    amount = db.Column(db.Float)
    status = db.Column(db.String(20), default='pending')  # pending/approved/rejected
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_at = db.Column(db.DateTime, nullable=True)
    user = db.relationship('User', backref='payments')
    plan = db.relationship('Plan', backref='payments')

# ─── Helpers ──────────────────────────────────────────────
def hash_password(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin'):
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated

def user_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('user_id'):
            return redirect(url_for('user_login'))
        return f(*args, **kwargs)
    return decorated

# ─── Init DB ──────────────────────────────────────────────
with app.app_context():
    db.create_all()
    if not Admin.query.first():
        db.session.add(Admin(username='admin', password_hash=hash_password('admin123')))
        db.session.add(ProxyConfig(host='', port=1080, username='', password=''))
        db.session.add(Plan(name='১ দিন', days=1, price=20))
        db.session.add(Plan(name='৭ দিন', days=7, price=100))
        db.session.add(Plan(name='৩০ দিন', days=30, price=300))
        db.session.commit()

# ═══════════════════════════════════════════════════════════
#  ADMIN ROUTES
# ═══════════════════════════════════════════════════════════
@app.route('/admin/login', methods=['GET','POST'])
def admin_login():
    error = None
    if request.method == 'POST':
        a = Admin.query.filter_by(username=request.form['username']).first()
        if a and a.password_hash == hash_password(request.form['password']):
            session['admin'] = True
            return redirect(url_for('admin_dashboard'))
        error = 'ভুল username বা password'
    return render_template('admin_login.html', error=error)

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin', None)
    return redirect(url_for('admin_login'))

@app.route('/admin')
@admin_required
def admin_dashboard():
    users = User.query.all()
    payments = Payment.query.order_by(Payment.submitted_at.desc()).limit(10).all()
    pending_count = Payment.query.filter_by(status='pending').count()
    active_users = sum(1 for u in users if u.subscription_end and u.subscription_end > datetime.utcnow())
    proxy = ProxyConfig.query.first()
    return render_template('admin_dashboard.html', users=users, payments=payments,
                           pending_count=pending_count, active_users=active_users, proxy=proxy)

@app.route('/admin/proxy', methods=['GET','POST'])
@admin_required
def admin_proxy():
    proxy = ProxyConfig.query.first()
    if request.method == 'POST':
        proxy.host = request.form['host']
        proxy.port = int(request.form['port'])
        proxy.username = request.form['username']
        proxy.password = request.form['password']
        proxy.updated_at = datetime.utcnow()
        db.session.commit()
        return redirect(url_for('admin_proxy'))
    return render_template('admin_proxy.html', proxy=proxy)

@app.route('/admin/plans', methods=['GET','POST'])
@admin_required
def admin_plans():
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'add':
            db.session.add(Plan(
                name=request.form['name'],
                days=int(request.form['days']),
                price=float(request.form['price'])
            ))
            db.session.commit()
        elif action == 'toggle':
            plan = Plan.query.get(int(request.form['plan_id']))
            plan.active = not plan.active
            db.session.commit()
        elif action == 'delete':
            plan = Plan.query.get(int(request.form['plan_id']))
            db.session.delete(plan)
            db.session.commit()
        return redirect(url_for('admin_plans'))
    plans = Plan.query.all()
    return render_template('admin_plans.html', plans=plans)

@app.route('/admin/payments')
@admin_required
def admin_payments():
    status = request.args.get('status', 'all')
    q = Payment.query.order_by(Payment.submitted_at.desc())
    if status != 'all':
        q = q.filter_by(status=status)
    payments = q.all()
    return render_template('admin_payments.html', payments=payments, status=status)

@app.route('/admin/payment/<int:pid>/action', methods=['POST'])
@admin_required
def payment_action(pid):
    payment = Payment.query.get_or_404(pid)
    action = request.form['action']
    payment.reviewed_at = datetime.utcnow()
    if action == 'approve':
        payment.status = 'approved'
        user = payment.user
        plan = payment.plan
        now = datetime.utcnow()
        if user.subscription_end and user.subscription_end > now:
            user.subscription_end += timedelta(days=plan.days)
        else:
            user.subscription_end = now + timedelta(days=plan.days)
    elif action == 'reject':
        payment.status = 'rejected'
    db.session.commit()
    return redirect(url_for('admin_payments'))

@app.route('/admin/users')
@admin_required
def admin_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin_users.html', users=users, now=datetime.utcnow())

@app.route('/admin/user/<int:uid>/toggle', methods=['POST'])
@admin_required
def toggle_user_subscription(uid):
    user = User.query.get_or_404(uid)
    user.subscription_end = None
    db.session.commit()
    return redirect(url_for('admin_users'))

# ─── API for client app (proxy fetch) ─────────────────────
@app.route('/api/proxy', methods=['POST'])
def api_get_proxy():
    data = request.get_json()
    user = User.query.filter_by(username=data.get('username')).first()
    if not user:
        return jsonify({'ok': False, 'msg': 'ব্যবহারকারী পাওয়া যায়নি'})
    if user.password_hash != hash_password(data.get('password', '')):
        return jsonify({'ok': False, 'msg': 'পাসওয়ার্ড ভুল'})
    if not user.subscription_end or user.subscription_end < datetime.utcnow():
        return jsonify({'ok': False, 'msg': 'সাবস্ক্রিপশন নেই বা মেয়াদ শেষ'})
    proxy = ProxyConfig.query.first()
    # Track bandwidth (approximate — client reports)
    mb = float(data.get('mb_used', 0))
    user.bandwidth_mb += mb
    db.session.commit()
    return jsonify({
        'ok': True,
        'host': proxy.host,
        'port': proxy.port,
        'username': proxy.username,
        'password': proxy.password,
        'expires': user.subscription_end.isoformat()
    })

@app.route('/api/status', methods=['POST'])
def api_status():
    data = request.get_json()
    user = User.query.filter_by(username=data.get('username')).first()
    if not user or user.password_hash != hash_password(data.get('password','')):
        return jsonify({'ok': False, 'msg': 'লগইন ব্যর্থ'})
    active = user.subscription_end and user.subscription_end > datetime.utcnow()
    return jsonify({
        'ok': True,
        'active': bool(active),
        'expires': user.subscription_end.isoformat() if user.subscription_end else None,
        'bandwidth_mb': round(user.bandwidth_mb, 2)
    })

# ═══════════════════════════════════════════════════════════
#  USER ROUTES
# ═══════════════════════════════════════════════════════════
@app.route('/')
def index():
    return redirect(url_for('user_login'))

@app.route('/register', methods=['GET','POST'])
def register():
    error = None
    if request.method == 'POST':
        if User.query.filter_by(username=request.form['username']).first():
            error = 'এই username ইতোমধ্যে আছে'
        else:
            db.session.add(User(
                username=request.form['username'],
                password_hash=hash_password(request.form['password']),
                email=request.form.get('email',''),
                phone=request.form.get('phone','')
            ))
            db.session.commit()
            return redirect(url_for('user_login'))
    return render_template('register.html', error=error)

@app.route('/login', methods=['GET','POST'])
def user_login():
    error = None
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and user.password_hash == hash_password(request.form['password']):
            session['user_id'] = user.id
            return redirect(url_for('user_dashboard'))
        error = 'ভুল username বা password'
    return render_template('user_login.html', error=error)

@app.route('/logout')
def user_logout():
    session.pop('user_id', None)
    return redirect(url_for('user_login'))

@app.route('/dashboard')
@user_required
def user_dashboard():
    user = User.query.get(session['user_id'])
    plans = Plan.query.filter_by(active=True).all()
    payments = Payment.query.filter_by(user_id=user.id).order_by(Payment.submitted_at.desc()).all()
    now = datetime.utcnow()
    return render_template('user_dashboard.html', user=user, plans=plans, payments=payments, now=now)

@app.route('/buy', methods=['POST'])
@user_required
def buy_plan():
    user = User.query.get(session['user_id'])
    plan = Plan.query.get(int(request.form['plan_id']))
    db.session.add(Payment(
        user_id=user.id,
        plan_id=plan.id,
        bkash_number=request.form['bkash_number'],
        transaction_id=request.form['transaction_id'],
        amount=plan.price
    ))
    db.session.commit()
    return redirect(url_for('user_dashboard'))

if __name__ == '__main__':
    app.run(debug=True, port=5000)
