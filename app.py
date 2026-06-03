from datetime import date, datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func

app = Flask(__name__, instance_relative_config=True)
app.config['SECRET_KEY'] = 'change-this-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///ems.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


class Department(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    description = db.Column(db.String(255))
    employees = db.relationship('Employee', backref='department', lazy=True)


class Employee(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    employee_code = db.Column(db.String(20), nullable=False, unique=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True)
    phone = db.Column(db.String(20))
    role = db.Column(db.String(120), nullable=False)
    salary = db.Column(db.Float, default=0)
    join_date = db.Column(db.Date, nullable=False, default=date.today)
    status = db.Column(db.String(20), default='Active')
    department_id = db.Column(db.Integer, db.ForeignKey('department.id'), nullable=False)
    attendance = db.relationship('Attendance', backref='employee', lazy=True, cascade='all, delete-orphan')
    leaves = db.relationship('LeaveRequest', backref='employee', lazy=True, cascade='all, delete-orphan')


class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey('employee.id'), nullable=False)
    attendance_date = db.Column(db.Date, nullable=False, default=date.today)
    check_in = db.Column(db.String(10), default='09:00')
    check_out = db.Column(db.String(10), default='18:00')
    status = db.Column(db.String(20), default='Present')


class LeaveRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.Integer, db.ForeignKey('employee.id'), nullable=False)
    leave_type = db.Column(db.String(50), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(20), default='Pending')


ADMIN_CREDENTIALS = {'username': 'admin', 'password': 'admin123'}


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get('user'):
            flash('Please login to continue.', 'warning')
            return redirect(url_for('login'))
        return view(*args, **kwargs)
    return wrapped


def seed_data():
    if Department.query.count() > 0:
        return

    engineering = Department(name='Engineering', description='Builds and maintains software products')
    hr = Department(name='Human Resources', description='Manages hiring and employee wellbeing')
    finance = Department(name='Finance', description='Handles payroll and budgets')
    db.session.add_all([engineering, hr, finance])
    db.session.flush()

    employees = [
        Employee(employee_code='EMP001', full_name='Ananya Rao', email='ananya@example.com', phone='9876543210', role='Software Engineer', salary=75000, join_date=date.today() - timedelta(days=420), status='Active', department_id=engineering.id),
        Employee(employee_code='EMP002', full_name='Rahul Varma', email='rahul@example.com', phone='9123456780', role='HR Manager', salary=68000, join_date=date.today() - timedelta(days=600), status='Active', department_id=hr.id),
        Employee(employee_code='EMP003', full_name='Sonia Patel', email='sonia@example.com', phone='9988776655', role='Accountant', salary=62000, join_date=date.today() - timedelta(days=320), status='Active', department_id=finance.id),
    ]
    db.session.add_all(employees)
    db.session.flush()

    today = date.today()
    attendance_records = []
    for emp in employees:
        for days_ago in range(6):
            current_day = today - timedelta(days=days_ago)
            status = 'Present' if days_ago != 2 else 'Remote'
            attendance_records.append(Attendance(employee_id=emp.id, attendance_date=current_day, check_in='09:15', check_out='18:10', status=status))
    db.session.add_all(attendance_records)

    leaves = [
        LeaveRequest(employee_id=employees[0].id, leave_type='Casual Leave', start_date=today + timedelta(days=5), end_date=today + timedelta(days=6), reason='Family function', status='Pending'),
        LeaveRequest(employee_id=employees[2].id, leave_type='Sick Leave', start_date=today - timedelta(days=4), end_date=today - timedelta(days=3), reason='Medical rest', status='Approved'),
    ]
    db.session.add_all(leaves)
    db.session.commit()


@app.route('/')
def home():
    return redirect(url_for('dashboard') if session.get('user') else url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        if username == ADMIN_CREDENTIALS['username'] and password == ADMIN_CREDENTIALS['password']:
            session['user'] = username
            flash('Login successful.', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid username or password.', 'danger')
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    total_employees = Employee.query.count()
    active_employees = Employee.query.filter_by(status='Active').count()
    departments = Department.query.count()
    pending_leaves = LeaveRequest.query.filter_by(status='Pending').count()
    recent_employees = Employee.query.order_by(Employee.id.desc()).limit(5).all()
    recent_leaves = LeaveRequest.query.order_by(LeaveRequest.id.desc()).limit(5).all()
    attendance_summary = db.session.query(Attendance.status, func.count(Attendance.id)).group_by(Attendance.status).all()
    return render_template(
        'dashboard.html',
        total_employees=total_employees,
        active_employees=active_employees,
        departments=departments,
        pending_leaves=pending_leaves,
        recent_employees=recent_employees,
        recent_leaves=recent_leaves,
        attendance_summary=attendance_summary,
    )


@app.route('/employees')
@login_required
def employees():
    query = request.args.get('q', '').strip()
    department_id = request.args.get('department', '').strip()
    data = Employee.query
    if query:
        like_query = f'%{query}%'
        data = data.filter((Employee.full_name.ilike(like_query)) | (Employee.email.ilike(like_query)) | (Employee.employee_code.ilike(like_query)))
    if department_id.isdigit():
        data = data.filter(Employee.department_id == int(department_id))
    employees_list = data.order_by(Employee.id.desc()).all()
    departments_list = Department.query.order_by(Department.name).all()
    return render_template('employees.html', employees=employees_list, departments=departments_list, query=query, selected_department=department_id)


@app.route('/employees/add', methods=['GET', 'POST'])
@login_required
def add_employee():
    departments = Department.query.order_by(Department.name).all()
    if request.method == 'POST':
        employee = Employee(
            employee_code=request.form['employee_code'].strip(),
            full_name=request.form['full_name'].strip(),
            email=request.form['email'].strip(),
            phone=request.form['phone'].strip(),
            role=request.form['role'].strip(),
            salary=float(request.form.get('salary') or 0),
            join_date=datetime.strptime(request.form['join_date'], '%Y-%m-%d').date(),
            status=request.form['status'],
            department_id=int(request.form['department_id'])
        )
        db.session.add(employee)
        db.session.commit()
        flash('Employee added successfully.', 'success')
        return redirect(url_for('employees'))
    return render_template('employee_form.html', departments=departments, employee=None)


@app.route('/employees/edit/<int:employee_id>', methods=['GET', 'POST'])
@login_required
def edit_employee(employee_id):
    employee = Employee.query.get_or_404(employee_id)
    departments = Department.query.order_by(Department.name).all()
    if request.method == 'POST':
        employee.employee_code = request.form['employee_code'].strip()
        employee.full_name = request.form['full_name'].strip()
        employee.email = request.form['email'].strip()
        employee.phone = request.form['phone'].strip()
        employee.role = request.form['role'].strip()
        employee.salary = float(request.form.get('salary') or 0)
        employee.join_date = datetime.strptime(request.form['join_date'], '%Y-%m-%d').date()
        employee.status = request.form['status']
        employee.department_id = int(request.form['department_id'])
        db.session.commit()
        flash('Employee updated successfully.', 'success')
        return redirect(url_for('employees'))
    return render_template('employee_form.html', departments=departments, employee=employee)


@app.route('/employees/delete/<int:employee_id>', methods=['POST'])
@login_required
def delete_employee(employee_id):
    employee = Employee.query.get_or_404(employee_id)
    db.session.delete(employee)
    db.session.commit()
    flash('Employee deleted successfully.', 'info')
    return redirect(url_for('employees'))


@app.route('/attendance', methods=['GET', 'POST'])
@login_required
def attendance():
    if request.method == 'POST':
        record = Attendance(
            employee_id=int(request.form['employee_id']),
            attendance_date=datetime.strptime(request.form['attendance_date'], '%Y-%m-%d').date(),
            check_in=request.form['check_in'],
            check_out=request.form['check_out'],
            status=request.form['status']
        )
        db.session.add(record)
        db.session.commit()
        flash('Attendance record saved.', 'success')
        return redirect(url_for('attendance'))
    employees_list = Employee.query.order_by(Employee.full_name).all()
    attendance_list = Attendance.query.order_by(Attendance.attendance_date.desc(), Attendance.id.desc()).limit(20).all()
    return render_template('attendance.html', employees=employees_list, attendance_records=attendance_list)


@app.route('/leaves', methods=['GET', 'POST'])
@login_required
def leaves():
    if request.method == 'POST':
        leave = LeaveRequest(
            employee_id=int(request.form['employee_id']),
            leave_type=request.form['leave_type'],
            start_date=datetime.strptime(request.form['start_date'], '%Y-%m-%d').date(),
            end_date=datetime.strptime(request.form['end_date'], '%Y-%m-%d').date(),
            reason=request.form['reason'].strip(),
            status=request.form['status']
        )
        db.session.add(leave)
        db.session.commit()
        flash('Leave request saved.', 'success')
        return redirect(url_for('leaves'))
    employees_list = Employee.query.order_by(Employee.full_name).all()
    leave_list = LeaveRequest.query.order_by(LeaveRequest.id.desc()).all()
    return render_template('leaves.html', employees=employees_list, leaves=leave_list)


@app.route('/reports')
@login_required
def reports():
    department_stats = db.session.query(Department.name, func.count(Employee.id)).join(Employee, Employee.department_id == Department.id).group_by(Department.name).all()
    leave_stats = db.session.query(LeaveRequest.status, func.count(LeaveRequest.id)).group_by(LeaveRequest.status).all()
    return render_template('reports.html', department_stats=department_stats, leave_stats=leave_stats)


@app.route('/api/dashboard-stats')
@login_required
def api_dashboard_stats():
    return jsonify({
        'totalEmployees': Employee.query.count(),
        'activeEmployees': Employee.query.filter_by(status='Active').count(),
        'pendingLeaves': LeaveRequest.query.filter_by(status='Pending').count(),
        'departments': Department.query.count(),
    })


with app.app_context():
    db.create_all()
    seed_data()


if __name__ == '__main__':
    app.run(debug=True)
