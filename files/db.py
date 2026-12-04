"""
AMIHAS Management System - Database layer
All functions open a short-lived connection so one failed query never
leaves the whole app in a broken transaction state.
"""

import psycopg2
from config import DB_CONFIG


def get_connection():
    return psycopg2.connect(**DB_CONFIG)


# ----------------------------------------------------------------------
# Schema creation
# ----------------------------------------------------------------------
SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS employees (
        id SERIAL PRIMARY KEY,
        first_name VARCHAR(50) NOT NULL CHECK (TRIM(first_name) <> ''),
        last_name VARCHAR(50) NOT NULL CHECK (TRIM(last_name) <> ''),
        phone_number VARCHAR(20) UNIQUE,
        email VARCHAR(100) UNIQUE,
        job_title VARCHAR(100) NOT NULL,
        department VARCHAR(100),
        hire_date DATE,
        salary NUMERIC(10,2) CHECK (salary >= 0),
        status VARCHAR(20) DEFAULT 'Active'
            CHECK (status IN ('Active', 'Inactive', 'Leave'))
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS clients (
        id SERIAL PRIMARY KEY,
        client_name VARCHAR(150) NOT NULL,
        client_type VARCHAR(20) NOT NULL CHECK (client_type IN ('Public', 'Private')),
        contact_name VARCHAR(100),
        phone_number VARCHAR(20),
        email VARCHAR(100),
        city VARCHAR(100),
        address VARCHAR(255)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS projects (
        id SERIAL PRIMARY KEY,
        project_name VARCHAR(150) NOT NULL,
        client_id INTEGER,
        city VARCHAR(100),
        start_date DATE,
        expected_end_date DATE,
        budget NUMERIC(15,2) CHECK (budget >= 0),
        status VARCHAR(30) DEFAULT 'Planned'
            CHECK (status IN ('Planned','In Progress','Paused','Completed','Cancelled')),
        progress NUMERIC(5,2) DEFAULT 0 CHECK (progress BETWEEN 0 AND 100),
        CONSTRAINT fk_project_client FOREIGN KEY (client_id)
            REFERENCES clients(id) ON DELETE SET NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS suppliers (
        id SERIAL PRIMARY KEY,
        supplier_name VARCHAR(150) NOT NULL,
        contact_name VARCHAR(100),
        phone_number VARCHAR(20),
        email VARCHAR(100),
        city VARCHAR(100),
        category VARCHAR(100),
        status VARCHAR(20) DEFAULT 'Active'
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS materials (
        id SERIAL PRIMARY KEY,
        material_name VARCHAR(150) NOT NULL,
        category VARCHAR(100),
        unit VARCHAR(20) NOT NULL,
        unit_price NUMERIC(12,2) CHECK (unit_price >= 0),
        stock_quantity NUMERIC(12,2) DEFAULT 0 CHECK (stock_quantity >= 0),
        minimum_stock NUMERIC(12,2) DEFAULT 0,
        supplier_id INTEGER,
        FOREIGN KEY (supplier_id) REFERENCES suppliers(id) ON DELETE SET NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS project_materials (
        id SERIAL PRIMARY KEY,
        project_id INTEGER NOT NULL,
        material_id INTEGER NOT NULL,
        quantity NUMERIC(12,2) NOT NULL CHECK (quantity > 0),
        used_date DATE DEFAULT CURRENT_DATE,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
        FOREIGN KEY (material_id) REFERENCES materials(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS equipment (
        id SERIAL PRIMARY KEY,
        equipment_name VARCHAR(150) NOT NULL,
        equipment_type VARCHAR(100),
        brand VARCHAR(100),
        registration_number VARCHAR(50) UNIQUE,
        purchase_date DATE,
        status VARCHAR(30) DEFAULT 'Available'
            CHECK (status IN ('Available','In Use','Maintenance','Out of Service')),
        project_id INTEGER,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE SET NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS invoices (
        id SERIAL PRIMARY KEY,
        invoice_number VARCHAR(50) NOT NULL UNIQUE,
        client_id INTEGER,
        project_id INTEGER,
        invoice_date DATE DEFAULT CURRENT_DATE,
        due_date DATE,
        total_amount NUMERIC(15,2) NOT NULL CHECK (total_amount >= 0),
        status VARCHAR(30) DEFAULT 'Pending'
            CHECK (status IN ('Pending','Partially Paid','Paid','Overdue','Cancelled')),
        FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE SET NULL,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE SET NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS payments (
        id SERIAL PRIMARY KEY,
        invoice_id INTEGER NOT NULL,
        payment_date DATE DEFAULT CURRENT_DATE,
        amount NUMERIC(15,2) NOT NULL CHECK (amount > 0),
        payment_method VARCHAR(30) CHECK (payment_method IN ('Cash','Bank Transfer','Cheque','Card')),
        reference_number VARCHAR(100),
        FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS attendance (
        id SERIAL PRIMARY KEY,
        employee_id INTEGER NOT NULL,
        project_id INTEGER,
        attendance_date DATE DEFAULT CURRENT_DATE,
        check_in TIME,
        check_out TIME,
        status VARCHAR(20) DEFAULT 'Present'
            CHECK (status IN ('Present','Absent','Late','Leave')),
        FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE SET NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS project_employees (
        id SERIAL PRIMARY KEY,
        project_id INTEGER NOT NULL,
        employee_id INTEGER NOT NULL,
        role_on_project VARCHAR(100),
        assigned_date DATE DEFAULT CURRENT_DATE,
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
        FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE,
        UNIQUE(project_id, employee_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS users (
        id SERIAL PRIMARY KEY,
        employee_id INTEGER UNIQUE,
        username VARCHAR(50) NOT NULL UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        role VARCHAR(30) NOT NULL DEFAULT 'User'
            CHECK (role IN ('Admin','Manager','Accountant','HR','Project Manager','User')),
        is_active BOOLEAN DEFAULT TRUE,
        FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE SET NULL
    )
    """,
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS security_question VARCHAR(255)",
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS security_answer_hash VARCHAR(255)",
]


def create_all_tables():
    conn = get_connection()
    try:
        cur = conn.cursor()
        for stmt in SCHEMA_STATEMENTS:
            cur.execute(stmt)
        conn.commit()
    finally:
        conn.close()


# ----------------------------------------------------------------------
# Auth helpers
# ----------------------------------------------------------------------
def count_users():
    result = run_query("SELECT COUNT(*) FROM users")
    return result[0][0] if result else 0


def get_user_by_username(username):
    """Returns (id, employee_id, username, password_hash, role, is_active,
    security_question, security_answer_hash) or None."""
    result = run_query(
        """SELECT id, employee_id, username, password_hash, role, is_active,
                  security_question, security_answer_hash
           FROM users WHERE username=%s""",
        (username,),
    )
    return result[0] if result else None


def reset_password(username, new_password_hash):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("UPDATE users SET password_hash=%s WHERE username=%s",
                     (new_password_hash, username))
        conn.commit()
    finally:
        conn.close()


# ----------------------------------------------------------------------
# Generic CRUD helpers
# ----------------------------------------------------------------------
def fetch_all(table, order_by="id"):
    """Returns (column_names, rows) for a whole table."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(f"SELECT * FROM {table} ORDER BY {order_by}")
        cols = [d.name for d in cur.description]
        rows = cur.fetchall()
        return cols, rows
    finally:
        conn.close()


def run_query(sql, params=None):
    """For read-only custom queries (lookups, dashboard stats)."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        return cur.fetchall()
    finally:
        conn.close()


def insert_record(table, data: dict):
    cols = list(data.keys())
    placeholders = ", ".join(["%s"] * len(cols))
    sql = f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({placeholders})"
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, list(data.values()))
        conn.commit()
    finally:
        conn.close()


def update_record(table, record_id, data: dict):
    set_clause = ", ".join([f"{c}=%s" for c in data.keys()])
    sql = f"UPDATE {table} SET {set_clause} WHERE id=%s"
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, list(data.values()) + [record_id])
        conn.commit()
    finally:
        conn.close()


def delete_record(table, record_id):
    sql = f"DELETE FROM {table} WHERE id=%s"
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, (record_id,))
        conn.commit()
    finally:
        conn.close()
