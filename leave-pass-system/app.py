import os
import secrets
import sqlite3
from datetime import datetime
from functools import wraps

import qrcode
from flask import Flask, flash, redirect, render_template, request, session, url_for

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "leave_system.db")
QR_DIR = os.path.join(BASE_DIR, "static", "qrcodes")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key")


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            full_name TEXT NOT NULL,
            department TEXT,
            photo_path TEXT
        );

        CREATE TABLE IF NOT EXISTS leave_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            reason TEXT NOT NULL,
            from_date TEXT NOT NULL,
            to_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'PENDING',
            out_token TEXT,
            in_token TEXT,
            created_at TEXT NOT NULL,
            approved_at TEXT,
            FOREIGN KEY(student_id) REFERENCES users(id)
        );
        """
    )

    default_users = [
        ("student1", "student123", "student", "Aarav Sharma", "CSE", "photos/student1.svg"),
        ("hod1", "hod123", "faculty", "Dr. Priya Menon", "CSE", None),
        ("security1", "security123", "security", "Rakesh Singh", "Campus Gate", None),
    ]

    for user in default_users:
        conn.execute(
            """
            INSERT OR IGNORE INTO users (username, password, role, full_name, department, photo_path)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            user,
        )

    conn.commit()
    conn.close()


def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            if role and session.get("role") != role:
                flash("Unauthorized access.", "danger")
                return redirect(url_for("dashboard"))
            return f(*args, **kwargs)

        return wrapped

    return decorator


def create_qr(token: str, pass_type: str):
    qr_data = f"{pass_type}:{token}"
    file_name = f"{pass_type}_{token}.png"
    file_path = os.path.join(QR_DIR, file_name)
    img = qrcode.make(qr_data)
    img.save(file_path)
    return f"qrcodes/{file_name}"


@app.route("/")
def index():
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()
        user = conn.execute(
            "SELECT * FROM users WHERE username=? AND password=?", (username, password)
        ).fetchone()
        conn.close()

        if user:
            session["user_id"] = user["id"]
            session["role"] = user["role"]
            session["full_name"] = user["full_name"]
            flash("Login successful", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid credentials", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out.", "info")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required()
def dashboard():
    role = session.get("role")
    if role == "student":
        return redirect(url_for("student_dashboard"))
    if role == "faculty":
        return redirect(url_for("faculty_dashboard"))
    return redirect(url_for("security_dashboard"))


@app.route("/student", methods=["GET", "POST"])
@login_required("student")
def student_dashboard():
    conn = get_db_connection()

    if request.method == "POST":
        conn.execute(
            """
            INSERT INTO leave_requests (student_id, reason, from_date, to_date, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                session["user_id"],
                request.form["reason"],
                request.form["from_date"],
                request.form["to_date"],
                datetime.utcnow().isoformat(),
            ),
        )
        conn.commit()
        flash("Leave request submitted to HOD.", "success")

    requests = conn.execute(
        """
        SELECT * FROM leave_requests
        WHERE student_id=?
        ORDER BY id DESC
        """,
        (session["user_id"],),
    ).fetchall()
    conn.close()

    return render_template("student_dashboard.html", requests=requests)


@app.route("/faculty", methods=["GET"])
@login_required("faculty")
def faculty_dashboard():
    conn = get_db_connection()
    requests = conn.execute(
        """
        SELECT lr.*, u.full_name, u.department
        FROM leave_requests lr
        JOIN users u ON u.id = lr.student_id
        ORDER BY lr.id DESC
        """
    ).fetchall()
    conn.close()
    return render_template("faculty_dashboard.html", requests=requests)


@app.route("/approve/<int:request_id>", methods=["POST"])
@login_required("faculty")
def approve_request(request_id):
    out_token = secrets.token_hex(8)
    in_token = secrets.token_hex(8)

    create_qr(out_token, "out")
    create_qr(in_token, "in")

    conn = get_db_connection()
    conn.execute(
        """
        UPDATE leave_requests
        SET status='APPROVED', out_token=?, in_token=?, approved_at=?
        WHERE id=? AND status='PENDING'
        """,
        (out_token, in_token, datetime.utcnow().isoformat(), request_id),
    )
    conn.commit()
    conn.close()

    flash("Request approved. Out pass and entry pass QR codes generated.", "success")
    return redirect(url_for("faculty_dashboard"))


@app.route("/security", methods=["GET", "POST"])
@login_required("security")
def security_dashboard():
    student_record = None
    message = None

    if request.method == "POST":
        scanned = request.form.get("qr_value", "").strip()
        token = scanned.split(":")[-1] if scanned else ""

        conn = get_db_connection()
        student_record = conn.execute(
            """
            SELECT lr.id as request_id, lr.status, lr.from_date, lr.to_date,
                   u.full_name, u.department, u.photo_path,
                   CASE
                     WHEN lr.out_token = ? THEN 'OUT PASS'
                     WHEN lr.in_token = ? THEN 'ENTRY PASS'
                   END AS pass_type
            FROM leave_requests lr
            JOIN users u ON u.id = lr.student_id
            WHERE (lr.out_token = ? OR lr.in_token = ?) AND lr.status='APPROVED'
            """,
            (token, token, token, token),
        ).fetchone()
        conn.close()

        if not student_record:
            message = "Invalid or unapproved QR code."

    return render_template(
        "security_dashboard.html", student_record=student_record, message=message
    )


if __name__ == "__main__":
    os.makedirs(QR_DIR, exist_ok=True)
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
