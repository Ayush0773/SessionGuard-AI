from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import uuid
from datetime import datetime
import numpy as np
from sklearn.ensemble import IsolationForest

app = Flask(__name__)
app.secret_key = "super_secret_demo_key"
DB_NAME = "monitor.db"

# Simple AI/ML model trained on normal login patterns: [hour_of_day, active_sessions_count]
def train_model():
    normal_data = []
    # Normal office hours (9 AM to 6 PM) with 1 active session
    for hour in range(9, 19):
        for _ in range(15):
            normal_data.append([hour, 1])
    model = IsolationForest(contamination=0.1, random_state=42)
    model.fit(np.array(normal_data))
    return model

ml_model = train_model()

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE,
            password TEXT,
            role TEXT,
            max_sessions INTEGER DEFAULT 1
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS active_sessions (
            session_id TEXT PRIMARY KEY,
            email TEXT,
            ip_address TEXT,
            device_info TEXT,
            login_time TEXT,
            risk_score INTEGER,
            status TEXT,
            is_active INTEGER DEFAULT 1
        )
    """)
    # Default demo users
    c.execute("INSERT OR IGNORE INTO users (email, password, role, max_sessions) VALUES (?, ?, ?, ?)",
              ("admin@company.com", "admin123", "admin", 5))
    c.execute("INSERT OR IGNORE INTO users (email, password, role, max_sessions) VALUES (?, ?, ?, ?)",
              ("emp101@company.com", "emp123", "employee", 1))
    conn.commit()
    conn.close()

def calculate_risk(hour, current_active_count, max_allowed):
    # ML anomaly score
    pred = ml_model.decision_function([[hour, current_active_count + 1]])[0]
    risk = int(max(0, min(100, (0.2 - pred) * 200)))
    # Rule boost if concurrent sessions exceed limit
    if current_active_count >= max_allowed:
        risk = max(risk, 80)
    if risk >= 70:
        status = "High Risk"
    elif risk >= 40:
        status = "Suspicious"
    else:
        status = "Safe"
    return risk, status

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email=? AND password=?", (email, password)).fetchone()

        if user:
            active_count = conn.execute(
                "SELECT COUNT(*) FROM active_sessions WHERE email=? AND is_active=1", (email,)
            ).fetchone()[0]

            now = datetime.now()
            risk_score, status = calculate_risk(now.hour, active_count, user["max_sessions"])

            sid = str(uuid.uuid4())
            ip = request.remote_addr or "127.0.0.1"
            device = request.headers.get("User-Agent", "Unknown Device")[:60]

            conn.execute("""
                INSERT INTO active_sessions (session_id, email, ip_address, device_info, login_time, risk_score, status, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1)
            """, (sid, email, ip, device, now.strftime("%Y-%m-%d %H:%M:%S"), risk_score, status))
            conn.commit()
            conn.close()

            session["session_id"] = sid
            session["email"] = email
            session["role"] = user["role"]

            if user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))
            return redirect(url_for("employee_home"))
        else:
            conn.close()
            flash("Invalid email or password!")

    return render_template("login.html")

@app.route("/employee")
def employee_home():
    if "session_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    row = conn.execute("SELECT is_active FROM active_sessions WHERE session_id=?", (session["session_id"],)).fetchone()
    conn.close()

    if not row or row["is_active"] == 0:
        session.clear()
        flash("You were logged out by Admin!")
        return redirect(url_for("login"))

    return f"""
    <div style='font-family:sans-serif; text-align:center; margin-top:60px;'>
        <h2>Welcome, {session['email']}</h2>
        <p>Your session is currently active and monitored.</p>
        <a href='/logout' style='padding:8px 16px; background:#e74c3c; color:#fff; text-decoration:none; border-radius:4px;'>Logout</a>
    </div>
    """

@app.route("/admin")
def admin_dashboard():
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = get_db()
    sessions = conn.execute("SELECT * FROM active_sessions WHERE is_active=1 ORDER BY login_time DESC").fetchall()
    conn.close()

    return render_template("admin.html", sessions=sessions)

@app.route("/force_logout/<sid>", methods=["POST"])
def force_logout(sid):
    if session.get("role") != "admin":
        return redirect(url_for("login"))

    conn = get_db()
    conn.execute("UPDATE active_sessions SET is_active=0 WHERE session_id=?", (sid,))
    conn.commit()
    conn.close()
    return redirect(url_for("admin_dashboard"))

@app.route("/logout")
def logout():
    sid = session.get("session_id")
    if sid:
        conn = get_db()
        conn.execute("UPDATE active_sessions SET is_active=0 WHERE session_id=?", (sid,))
        conn.commit()
        conn.close()
    session.clear()
    return redirect(url_for("login"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)