from flask import Flask, render_template, request, redirect, session, send_file, flash, jsonify
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import datetime, timedelta
from collections import defaultdict
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend for web apps
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import os
import csv
import io
import re
import logging
from functools import wraps
import secrets

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)
csrf = CSRFProtect(app)

# Logging Configuration
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Constants
MIN_USERNAME_LENGTH = 3
MAX_USERNAME_LENGTH = 30
MIN_PASSWORD_LENGTH = 6
MAX_PASSWORD_LENGTH = 50


# ---------- DATABASE ----------
def init_db():
    """Initialize database with all tables"""
    conn = sqlite3.connect("study.db")
    cursor = conn.cursor()

    # Users table with enhanced fields
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        email TEXT UNIQUE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        daily_goal INTEGER DEFAULT 2,
        last_login TIMESTAMP,
        verification_token TEXT,
        verified BOOLEAN DEFAULT 0
    )
    """)

    # Study records table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS study(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        date TEXT NOT NULL,
        topic TEXT NOT NULL,
        hours REAL NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(username) REFERENCES users(username)
    )
    """)

    # Study goals table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS goals(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        goal_name TEXT NOT NULL,
        target_hours REAL NOT NULL,
        deadline TEXT,
        completed BOOLEAN DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(username) REFERENCES users(username)
    )
    """)

    # User settings table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user_settings(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        dark_mode BOOLEAN DEFAULT 0,
        email_notifications BOOLEAN DEFAULT 0,
        theme TEXT DEFAULT 'light',
        FOREIGN KEY(username) REFERENCES users(username)
    )
    """)

    conn.commit()
    conn.close()
    logger.info("Database initialized successfully")

init_db()


# ---------- VALIDATION HELPERS ----------
def is_valid_username(username):
    """Validate username format"""
    if not username or len(username) < MIN_USERNAME_LENGTH or len(username) > MAX_USERNAME_LENGTH:
        return False, f"Username must be {MIN_USERNAME_LENGTH}-{MAX_USERNAME_LENGTH} characters"
    if not re.match("^[a-zA-Z0-9_]+$", username):
        return False, "Username can only contain letters, numbers, and underscores"
    return True, ""

def is_valid_password(password):
    """Validate password strength"""
    if not password or len(password) < MIN_PASSWORD_LENGTH or len(password) > MAX_PASSWORD_LENGTH:
        return False, f"Password must be {MIN_PASSWORD_LENGTH}-{MAX_PASSWORD_LENGTH} characters"
    if not re.search(r"[a-z]", password):
        return False, "Password must contain lowercase letters"
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain uppercase letters"
    if not re.search(r"[0-9]", password):
        return False, "Password must contain numbers"
    return True, ""

def is_valid_email(email):
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def login_required(f):
    """Decorator to require login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user" not in session:
            flash("Please login first", "warning")
            return redirect("/")
        return f(*args, **kwargs)
    return decorated_function


# ---------- SIGNUP ----------
@app.route("/signup", methods=["GET","POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        confirm_password = request.form.get("confirm_password", "").strip()

        # Validations
        valid_username, msg = is_valid_username(username)
        if not valid_username:
            flash(msg, "danger")
            logger.warning(f"Invalid signup attempt: {msg}")
            return redirect("/signup")

        valid_password, msg = is_valid_password(password)
        if not valid_password:
            flash(msg, "danger")
            return redirect("/signup")

        if password != confirm_password:
            flash("Passwords do not match", "danger")
            return redirect("/signup")

        conn = sqlite3.connect("study.db")
        cursor = conn.cursor()

        try:
            hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
            cursor.execute(
                "INSERT INTO users(username, password) VALUES (?, ?)",
                (username, hashed_password)
            )
            
            # Create user settings
            cursor.execute(
                "INSERT INTO user_settings(username, dark_mode) VALUES (?, ?)",
                (username, 0)
            )
            
            conn.commit()
            conn.close()
            
            flash("Account created successfully! Please login.", "success")
            logger.info(f"New user registered: {username}")
            return redirect("/")
        
        except sqlite3.IntegrityError:
            conn.close()
            flash("Username already exists", "danger")
            logger.warning(f"Duplicate username signup attempt: {username}")
            return redirect("/signup")
        except Exception as e:
            conn.close()
            flash("An error occurred. Please try again.", "danger")
            logger.error(f"Signup error: {str(e)}")
            return redirect("/signup")

    return render_template("signup.html")


# ---------- LOGIN ----------
@app.route("/", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        if not username or not password:
            flash("Please enter username and password", "danger")
            return redirect("/")

        conn = sqlite3.connect("study.db")
        cursor = conn.cursor()

        try:
            cursor.execute(
                "SELECT id, password FROM users WHERE username=?",
                (username,)
            )

            user = cursor.fetchone()
            
            if user and check_password_hash(user[1], password):
                session["user"] = username
                
                # Update last login
                cursor.execute(
                    "UPDATE users SET last_login=? WHERE username=?",
                    (datetime.now(), username)
                )
                conn.commit()
                
                flash(f"Welcome back, {username}!", "success")
                logger.info(f"User logged in: {username}")
                return redirect("/dashboard")
            else:
                flash("Invalid username or password", "danger")
                logger.warning(f"Failed login attempt for: {username}")
                return redirect("/")
        
        except Exception as e:
            flash("An error occurred. Please try again.", "danger")
            logger.error(f"Login error: {str(e)}")
            return redirect("/")
        
        finally:
            conn.close()

    return render_template("login.html")


# ---------- DASHBOARD ----------
@app.route("/dashboard", methods=["GET","POST"])
@login_required
def dashboard():
    username = session["user"]
    conn = sqlite3.connect("study.db")
    cursor = conn.cursor()

    # Save Study Record
    if request.method == "POST":
        topic = request.form.get("topic", "").strip()
        hours = request.form.get("hours", "").strip()

        # Validation
        if not topic or len(topic) < 2 or len(topic) > 100:
            flash("Topic must be 2-100 characters", "danger")
            return redirect("/dashboard")

        try:
            hours = float(hours)
            if hours <= 0 or hours > 24:
                flash("Hours must be between 0 and 24", "danger")
                return redirect("/dashboard")
        except ValueError:
            flash("Invalid hours value", "danger")
            return redirect("/dashboard")

        date = datetime.now().strftime("%Y-%m-%d")

        try:
            cursor.execute(
                "INSERT INTO study(username, date, topic, hours) VALUES (?, ?, ?, ?)",
                (username, date, topic, hours)
            )
            conn.commit()
            flash(f"Study session added: {topic} ({hours} hours)", "success")
            logger.info(f"Study record added for {username}: {topic} - {hours}h")
        except Exception as e:
            flash("Error saving study record", "danger")
            logger.error(f"Error saving study record: {str(e)}")

    # Fetch Records with pagination
    page = request.args.get('page', 1, type=int)
    records_per_page = 10

    cursor.execute(
        "SELECT COUNT(*) FROM study WHERE username=?",
        (username,)
    )
    total_records = cursor.fetchone()[0]

    cursor.execute(
        "SELECT * FROM study WHERE username=? ORDER BY id DESC LIMIT ? OFFSET ?",
        (username, records_per_page, (page - 1) * records_per_page)
    )
    records = cursor.fetchall()

    # Calculate statistics
    cursor.execute(
        "SELECT SUM(hours) FROM study WHERE username=?",
        (username,)
    )
    total_hours = cursor.fetchone()[0] or 0

    cursor.execute(
        "SELECT COUNT(DISTINCT date) FROM study WHERE username=?",
        (username,)
    )
    study_days = cursor.fetchone()[0] or 0

    cursor.execute(
        "SELECT COUNT(DISTINCT topic) FROM study WHERE username=?",
        (username,)
    )
    total_topics = cursor.fetchone()[0] or 0

    # Get user settings
    cursor.execute(
        "SELECT daily_goal FROM users WHERE username=?",
        (username,)
    )
    daily_goal = cursor.fetchone()
    daily_goal = daily_goal[0] if daily_goal else 2

    cursor.execute(
        "SELECT dark_mode FROM user_settings WHERE username=?",
        (username,)
    )
    settings = cursor.fetchone()
    dark_mode = settings[0] if settings else 0

    conn.close()

    # Calculate average
    avg_hours = total_hours / study_days if study_days > 0 else 0

    # Calculate study streak
    cursor = sqlite3.connect("study.db").cursor()
    cursor.execute(
        "SELECT DISTINCT date FROM study WHERE username=? ORDER BY date DESC",
        (username,)
    )
    dates = [row[0] for row in cursor.fetchall()]
    cursor.close()

    streak = calculate_streak(dates)

    total_pages = (total_records + records_per_page - 1) // records_per_page

    return render_template(
        "dashboard.html",
        records=records,
        user=username,
        page=page,
        total_pages=total_pages,
        total_hours=round(total_hours, 2),
        study_days=study_days,
        total_topics=total_topics,
        avg_hours=round(avg_hours, 2),
        daily_goal=daily_goal,
        streak=streak,
        dark_mode=dark_mode
    )


def calculate_streak(dates):
    """Calculate current study streak"""
    if not dates:
        return 0
    
    streak = 1
    dates_obj = [datetime.strptime(d, "%Y-%m-%d").date() for d in dates]
    
    for i in range(len(dates_obj) - 1):
        if (dates_obj[i] - dates_obj[i + 1]).days == 1:
            streak += 1
        else:
            break
    
    return streak


# ---------- DELETE ----------
@app.route("/delete/<int:id>")
@login_required
def delete(id):
    username = session["user"]
    conn = sqlite3.connect("study.db")
    cursor = conn.cursor()

    try:
        # Verify ownership
        cursor.execute(
            "SELECT username FROM study WHERE id=?",
            (id,)
        )
        record = cursor.fetchone()

        if record and record[0] == username:
            cursor.execute("DELETE FROM study WHERE id=?", (id,))
            conn.commit()
            flash("Study record deleted", "success")
            logger.info(f"Study record deleted: {id} by {username}")
        else:
            flash("Record not found or unauthorized", "danger")
            logger.warning(f"Unauthorized delete attempt by {username}")

    except Exception as e:
        flash("Error deleting record", "danger")
        logger.error(f"Delete error: {str(e)}")

    finally:
        conn.close()

    return redirect("/dashboard")


# ---------- CHART & ANALYTICS ----------
@app.route("/chart")
@login_required
def chart():
    username = session["user"]
    chart_type = request.args.get('type', 'daily')

    conn = sqlite3.connect("study.db")
    cursor = conn.cursor()

    cursor.execute("SELECT date, hours FROM study WHERE username=?", (username,))
    data = cursor.fetchall()
    conn.close()

    if not data:
        flash("No study data available", "info")
        return redirect("/dashboard")

    daily = defaultdict(float)
    for d, h in data:
        daily[d] += h

    if not os.path.exists("static"):
        os.makedirs("static")

    plt.style.use('seaborn-v0_8-darkgrid')
    fig, ax = plt.subplots(figsize=(12, 6))

    if chart_type == 'daily':
        dates = sorted(daily.keys())
        hours = [daily[d] for d in dates]
        ax.bar(dates, hours, color='#3498db', alpha=0.8, edgecolor='black')
        ax.set_title('Daily Study Hours', fontsize=16, fontweight='bold')
        ax.set_ylabel('Hours', fontsize=12)
        plt.xticks(rotation=45, ha='right')

    elif chart_type == 'weekly':
        weekly = defaultdict(float)
        for d, h in data:
            week_start = (datetime.strptime(d, "%Y-%m-%d") - timedelta(days=datetime.strptime(d, "%Y-%m-%d").weekday())).strftime("%Y-%m-%d")
            weekly[week_start] += h
        
        weeks = sorted(weekly.keys())
        hours = [weekly[w] for w in weeks]
        ax.bar(weeks, hours, color='#2ecc71', alpha=0.8, edgecolor='black', width=5)
        ax.set_title('Weekly Study Hours', fontsize=16, fontweight='bold')
        ax.set_ylabel('Hours', fontsize=12)
        plt.xticks(rotation=45, ha='right')

    elif chart_type == 'monthly':
        monthly = defaultdict(float)
        for d, h in data:
            month = d[:7]  # YYYY-MM
            monthly[month] += h
        
        months = sorted(monthly.keys())
        hours = [monthly[m] for m in months]
        ax.bar(months, hours, color='#e74c3c', alpha=0.8, edgecolor='black')
        ax.set_title('Monthly Study Hours', fontsize=16, fontweight='bold')
        ax.set_ylabel('Hours', fontsize=12)
        plt.xticks(rotation=45, ha='right')

    elif chart_type == 'topic':
        cursor = sqlite3.connect("study.db").cursor()
        cursor.execute("SELECT topic, SUM(hours) FROM study WHERE username=? GROUP BY topic ORDER BY SUM(hours) DESC", (username,))
        topic_data = cursor.fetchall()
        cursor.close()
        
        topics_list = [t[0][:15] for t in topic_data]
        hours_list = [t[1] for t in topic_data]
        
        ax.barh(topics_list, hours_list, color='#9b59b6', alpha=0.8, edgecolor='black')
        ax.set_title('Study Hours by Topic', fontsize=16, fontweight='bold')
        ax.set_xlabel('Hours', fontsize=12)

    plt.tight_layout()
    plt.savefig("static/chart.png", dpi=100, bbox_inches='tight')
    plt.close()

    return send_file("static/chart.png", mimetype="image/png")


# ---------- STATISTICS API ----------
@app.route("/api/statistics")
@login_required
def get_statistics():
    username = session["user"]
    conn = sqlite3.connect("study.db")
    cursor = conn.cursor()

    cursor.execute("SELECT SUM(hours), COUNT(*), COUNT(DISTINCT date), COUNT(DISTINCT topic) FROM study WHERE username=?", (username,))
    total_hours, records_count, study_days, topics_count = cursor.fetchone()

    cursor.execute("SELECT topic, SUM(hours) FROM study WHERE username=? GROUP BY topic ORDER BY SUM(hours) DESC LIMIT 5", (username,))
    top_topics = cursor.fetchall()

    conn.close()

    return jsonify({
        "total_hours": round(total_hours or 0, 2),
        "records": records_count or 0,
        "study_days": study_days or 0,
        "topics": topics_count or 0,
        "top_topics": top_topics
    })


# ---------- EXPORT DATA ----------
@app.route("/export")
@login_required
def export_data():
    username = session["user"]
    conn = sqlite3.connect("study.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id, username, date, topic, hours FROM study WHERE username=? ORDER BY date DESC",
        (username,)
    )
    records = cursor.fetchall()
    conn.close()

    if not records:
        flash("No data to export", "warning")
        return redirect("/dashboard")

    # Create CSV
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Username', 'Date', 'Topic', 'Hours'])
    writer.writerows(records)

    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode()),
        mimetype="text/csv",
        as_attachment=True,
        attachment_filename=f"study_data_{datetime.now().strftime('%Y%m%d')}.csv"
    )


# ---------- LOGOUT ----------
@app.route("/logout")
def logout():
    username = session.get("user")
    session.clear()
    if username:
        logger.info(f"User logged out: {username}")
    flash("You have been logged out", "success")
    return redirect("/")


# ---------- USER PROFILE ----------
@app.route("/profile")
@login_required
def profile():
    username = session["user"]
    conn = sqlite3.connect("study.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT username, created_at, last_login, daily_goal FROM users WHERE username=?",
        (username,)
    )
    user_data = cursor.fetchone()

    cursor.execute("SELECT SUM(hours) FROM study WHERE username=?", (username,))
    total_hours = cursor.fetchone()[0] or 0

    cursor.execute("SELECT dark_mode FROM user_settings WHERE username=?", (username,))
    settings = cursor.fetchone()
    dark_mode = settings[0] if settings else 0

    conn.close()

    return render_template(
        "profile.html",
        user=user_data[0],
        created_at=user_data[1],
        last_login=user_data[2],
        daily_goal=user_data[3],
        total_hours=round(total_hours, 2),
        dark_mode=dark_mode
    )


# ---------- UPDATE SETTINGS ----------
@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    username = session["user"]
    conn = sqlite3.connect("study.db")
    cursor = conn.cursor()

    if request.method == "POST":
        action = request.form.get("action")

        if action == "update_goal":
            daily_goal = request.form.get("daily_goal", "2")
            try:
                daily_goal = int(daily_goal)
                if daily_goal <= 0 or daily_goal > 24:
                    flash("Daily goal must be between 1-24 hours", "danger")
                else:
                    cursor.execute(
                        "UPDATE users SET daily_goal=? WHERE username=?",
                        (daily_goal, username)
                    )
                    conn.commit()
                    flash("Daily goal updated successfully", "success")
                    logger.info(f"Daily goal updated for {username}: {daily_goal}h")
            except ValueError:
                flash("Invalid goal value", "danger")

        elif action == "toggle_dark_mode":
            cursor.execute(
                "SELECT dark_mode FROM user_settings WHERE username=?",
                (username,)
            )
            result = cursor.fetchone()
            current_mode = result[0] if result else 0
            new_mode = 1 - current_mode

            if result:
                cursor.execute(
                    "UPDATE user_settings SET dark_mode=? WHERE username=?",
                    (new_mode, username)
                )
            else:
                cursor.execute(
                    "INSERT INTO user_settings(username, dark_mode) VALUES (?, ?)",
                    (username, new_mode)
                )

            conn.commit()
            flash("Theme updated successfully", "success")

        elif action == "change_password":
            old_password = request.form.get("old_password", "")
            new_password = request.form.get("new_password", "")
            confirm_password = request.form.get("confirm_password", "")

            cursor.execute("SELECT password FROM users WHERE username=?", (username,))
            hashed_pwd = cursor.fetchone()[0]

            if not check_password_hash(hashed_pwd, old_password):
                flash("Current password is incorrect", "danger")
            elif new_password != confirm_password:
                flash("New passwords do not match", "danger")
            else:
                valid_pwd, msg = is_valid_password(new_password)
                if not valid_pwd:
                    flash(msg, "danger")
                else:
                    new_hashed = generate_password_hash(new_password, method='pbkdf2:sha256')
                    cursor.execute(
                        "UPDATE users SET password=? WHERE username=?",
                        (new_hashed, username)
                    )
                    conn.commit()
                    flash("Password changed successfully", "success")
                    logger.info(f"Password changed for {username}")

        conn.commit()

    # Get current settings
    cursor.execute("SELECT daily_goal FROM users WHERE username=?", (username,))
    goal_data = cursor.fetchone()
    daily_goal = goal_data[0] if goal_data else 2

    cursor.execute("SELECT dark_mode FROM user_settings WHERE username=?", (username,))
    settings_data = cursor.fetchone()
    dark_mode = settings_data[0] if settings_data else 0

    conn.close()

    return render_template("settings.html", daily_goal=daily_goal, dark_mode=dark_mode)


# ---------- GOALS MANAGEMENT ----------
@app.route("/goals")
@login_required
def goals():
    username = session["user"]
    conn = sqlite3.connect("study.db")
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id, goal_name, target_hours, deadline, completed FROM goals WHERE username=? ORDER BY id DESC",
        (username,)
    )
    user_goals = cursor.fetchall()
    conn.close()

    return render_template("goals.html", goals=user_goals, user=username)


@app.route("/add_goal", methods=["POST"])
@login_required
def add_goal():
    username = session["user"]
    goal_name = request.form.get("goal_name", "").strip()
    target_hours = request.form.get("target_hours", "").strip()
    deadline = request.form.get("deadline", "").strip()

    if not goal_name or len(goal_name) < 2 or len(goal_name) > 100:
        flash("Goal name must be 2-100 characters", "danger")
        return redirect("/goals")

    try:
        target_hours = float(target_hours)
        if target_hours <= 0:
            flash("Target hours must be positive", "danger")
            return redirect("/goals")
    except ValueError:
        flash("Invalid target hours", "danger")
        return redirect("/goals")

    conn = sqlite3.connect("study.db")
    cursor = conn.cursor()

    try:
        cursor.execute(
            "INSERT INTO goals(username, goal_name, target_hours, deadline) VALUES (?, ?, ?, ?)",
            (username, goal_name, target_hours, deadline or None)
        )
        conn.commit()
        flash(f"Goal '{goal_name}' created successfully", "success")
        logger.info(f"Goal created for {username}: {goal_name}")
    except Exception as e:
        flash("Error creating goal", "danger")
        logger.error(f"Goal creation error: {str(e)}")
    finally:
        conn.close()

    return redirect("/goals")


@app.route("/delete_goal/<int:goal_id>")
@login_required
def delete_goal(goal_id):
    username = session["user"]
    conn = sqlite3.connect("study.db")
    cursor = conn.cursor()

    try:
        cursor.execute(
            "SELECT username FROM goals WHERE id=?",
            (goal_id,)
        )
        goal = cursor.fetchone()

        if goal and goal[0] == username:
            cursor.execute("DELETE FROM goals WHERE id=?", (goal_id,))
            conn.commit()
            flash("Goal deleted", "success")
            logger.info(f"Goal deleted: {goal_id} by {username}")
        else:
            flash("Goal not found or unauthorized", "danger")
    except Exception as e:
        flash("Error deleting goal", "danger")
        logger.error(f"Goal deletion error: {str(e)}")
    finally:
        conn.close()

    return redirect("/goals")


# ---------- ERROR HANDLERS ----------
@app.errorhandler(404)
def page_not_found(error):
    logger.warning(f"404 error: {error}")
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"500 error: {error}")
    return render_template('500.html'), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
