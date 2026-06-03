# Employee Management System

A complete starter Employee Management System built with Flask, SQLite, HTML, CSS, and JavaScript.

## Features
- Admin login
- Dashboard with KPIs
- Employee CRUD
- Attendance management
- Leave management
- Reports page
- SQLite database with seeded sample data

## Default Login
- Username: `admin`
- Password: `admin123`

## Project Structure
```bash
employee-management-system/
├── app.py
├── requirements.txt
├── README.md
├── instance/
├── static/
│   ├── css/style.css
│   └── js/app.js
└── templates/
    ├── base.html
    ├── login.html
    ├── dashboard.html
    ├── employees.html
    ├── employee_form.html
    ├── attendance.html
    ├── leaves.html
    └── reports.html
```

## How to Run
```bash
python -m venv venv
source venv/bin/activate    # Linux/Mac
venv\Scripts\activate       # Windows
pip install -r requirements.txt
python app.py
```

Open: `http://127.0.0.1:5000`
