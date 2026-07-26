from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)

import sqlite3
import os


app = Flask(__name__)
app.secret_key = "event_registration_secret"


# =====================================================
# DATABASE CONNECTION
# =====================================================

DATABASE_PATH = os.path.join(app.root_path, "database.db")


def get_db_connection():

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    return conn


# =====================================================
# CREATE DATABASE TABLES
# =====================================================

def create_database():

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admin(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS events(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            venue TEXT NOT NULL,
            description TEXT,
            image TEXT DEFAULT 'default.jpg'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS registrations(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            event_id INTEGER NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(event_id) REFERENCES events(id)
        )
    """)

    cursor.execute("""
        INSERT OR IGNORE INTO admin(username, password)
        VALUES('admin', 'admin123')
    """)

    conn.commit()
    conn.close()


# =====================================================
# INSERT SAMPLE EVENTS
# =====================================================

def insert_sample_events():

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM events")
    event_count = cursor.fetchone()[0]

    # Insert sample events only when the table is empty
    if event_count == 0:

        sample_events = [

            (
                "Tech Fest 2026",
                "2026-08-10",
                "10:00 AM",
                "College Auditorium",
                "Technology Exhibition and Coding Contest",
                "tech.jpg"
            ),

            (
                "Cultural Fest",
                "2026-08-20",
                "2:00 PM",
                "Open Ground",
                "Dance, Singing and Drama Competitions",
                "cultural.jpg"
            ),

            (
                "Sports Meet",
                "2026-09-05",
                "9:00 AM",
                "Sports Complex",
                "Indoor and Outdoor Sports Events",
                "sports.jpg"
            )

        ]

        cursor.executemany("""
            INSERT INTO events(
                title,
                date,
                time,
                venue,
                description,
                image
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, sample_events)

        conn.commit()

    conn.close()


create_database()
insert_sample_events()


# =====================================================
# HOME
# =====================================================

@app.route("/")
def home():

    return render_template("index.html")


# =====================================================
# USER REGISTRATION
# =====================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()

        if not name or not email or not password:

            flash("Please fill in all fields.", "danger")
            return render_template("register.html")

        conn = get_db_connection()
        cursor = conn.cursor()

        try:

            cursor.execute("""
                INSERT INTO users(name, email, password)
                VALUES (?, ?, ?)
            """, (name, email, password))

            conn.commit()

            flash(
                "Registration successful! Please log in.",
                "success"
            )

            return redirect(url_for("login"))

        except sqlite3.IntegrityError:

            flash(
                "An account with this email already exists.",
                "danger"
            )

        finally:

            conn.close()

    return render_template("register.html")


# =====================================================
# USER LOGIN
# =====================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM users
            WHERE email = ? AND password = ?
        """, (email, password))

        user = cursor.fetchone()

        conn.close()

        if user:

            # Remove an old admin session if present
            session.pop("admin", None)

            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            flash("Login successful!", "success")

            return redirect(url_for("events"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


# =====================================================
# VIEW ALL EVENTS
# =====================================================

@app.route("/events")
def events():

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM events
        ORDER BY date ASC, time ASC
    """)

    all_events = cursor.fetchall()

    conn.close()

    return render_template(
        "events.html",
        events=all_events
    )


# =====================================================
# REGISTER FOR AN EVENT
# =====================================================

@app.route("/register-event/<int:event_id>")
def register_event(event_id):

    if "user_id" not in session:

        flash("Please log in before registering.", "danger")
        return redirect(url_for("login"))

    conn = get_db_connection()
    cursor = conn.cursor()

    # Confirm the event exists
    cursor.execute("""
        SELECT id
        FROM events
        WHERE id = ?
    """, (event_id,))

    event = cursor.fetchone()

    if event is None:

        conn.close()

        flash("The selected event does not exist.", "danger")
        return redirect(url_for("events"))

    # Check whether the user already registered
    cursor.execute("""
        SELECT id
        FROM registrations
        WHERE user_id = ? AND event_id = ?
    """, (session["user_id"], event_id))

    existing_registration = cursor.fetchone()

    if existing_registration:

        flash(
            "You have already registered for this event!",
            "warning"
        )

    else:

        cursor.execute("""
            INSERT INTO registrations(user_id, event_id)
            VALUES (?, ?)
        """, (session["user_id"], event_id))

        conn.commit()

        flash(
            "Event registered successfully!",
            "success"
        )

    conn.close()

    return redirect(url_for("my_events"))


# =====================================================
# USER'S REGISTERED EVENTS
# =====================================================

@app.route("/my-events")
def my_events():

    if "user_id" not in session:

        flash("Please log in first.", "danger")
        return redirect(url_for("login"))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT events.*
        FROM registrations
        INNER JOIN events
            ON registrations.event_id = events.id
        WHERE registrations.user_id = ?
        ORDER BY events.date ASC, events.time ASC
    """, (session["user_id"],))

    registered_events = cursor.fetchall()

    conn.close()

    return render_template(
        "my_events.html",
        events=registered_events
    )


# =====================================================
# CANCEL EVENT REGISTRATION
# =====================================================

@app.route("/cancel-registration/<int:event_id>")
def cancel_registration(event_id):

    if "user_id" not in session:

        flash("Please log in first.", "danger")
        return redirect(url_for("login"))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM registrations
        WHERE user_id = ? AND event_id = ?
    """, (session["user_id"], event_id))

    conn.commit()
    conn.close()

    flash("Event registration cancelled.", "success")

    return redirect(url_for("my_events"))


# =====================================================
# ADMIN LOGIN
# =====================================================

@app.route("/admin", methods=["GET", "POST"])
def admin():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM admin
            WHERE username = ? AND password = ?
        """, (username, password))

        admin_user = cursor.fetchone()

        conn.close()

        if admin_user:

            # Remove an old user session if present
            session.pop("user_id", None)
            session.pop("user_name", None)

            session["admin"] = admin_user["username"]

            flash("Admin login successful!", "success")

            return redirect(url_for("dashboard"))

        flash("Invalid admin username or password.", "danger")

    return render_template("admin_login.html")


# =====================================================
# ADMIN DASHBOARD
# =====================================================

@app.route("/dashboard")
def dashboard():

    if "admin" not in session:

        flash("Please log in as admin.", "danger")
        return redirect(url_for("admin"))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM events
        ORDER BY date ASC
    """)

    all_events = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM events")
    total_events = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM registrations")
    total_registrations = cursor.fetchone()[0]

    conn.close()

    return render_template(
        "admin_dashboard.html",
        events=all_events,
        total_users=total_users,
        total_events=total_events,
        total_registrations=total_registrations
    )


# =====================================================
# ADD EVENT
# =====================================================

@app.route("/add-event", methods=["GET", "POST"])
def add_event():

    if "admin" not in session:

        flash("Please log in as admin.", "danger")
        return redirect(url_for("admin"))

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        date = request.form.get("date", "").strip()
        time = request.form.get("time", "").strip()
        venue = request.form.get("venue", "").strip()
        description = request.form.get("description", "").strip()
        image = request.form.get("image", "").strip()

        if not image:
            image = "default.jpg"

        if not title or not date or not time or not venue:

            flash(
                "Please fill in all required event details.",
                "danger"
            )

            return render_template("add_event.html")

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO events(
                title,
                date,
                time,
                venue,
                description,
                image
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            title,
            date,
            time,
            venue,
            description,
            image
        ))

        conn.commit()
        conn.close()

        flash("Event added successfully!", "success")

        return redirect(url_for("dashboard"))

    return render_template("add_event.html")


# =====================================================
# EDIT EVENT
# =====================================================

@app.route("/edit-event/<int:event_id>", methods=["GET", "POST"])
def edit_event(event_id):

    if "admin" not in session:

        flash("Please log in as admin.", "danger")
        return redirect(url_for("admin"))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM events
        WHERE id = ?
    """, (event_id,))

    event = cursor.fetchone()

    if event is None:

        conn.close()

        flash("Event not found.", "danger")
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        date = request.form.get("date", "").strip()
        time = request.form.get("time", "").strip()
        venue = request.form.get("venue", "").strip()
        description = request.form.get("description", "").strip()
        image = request.form.get("image", "").strip()

        if not image:
            image = event["image"]

        cursor.execute("""
            UPDATE events
            SET title = ?,
                date = ?,
                time = ?,
                venue = ?,
                description = ?,
                image = ?
            WHERE id = ?
        """, (
            title,
            date,
            time,
            venue,
            description,
            image,
            event_id
        ))

        conn.commit()
        conn.close()

        flash("Event updated successfully!", "success")

        return redirect(url_for("dashboard"))

    conn.close()

    return render_template(
        "edit_event.html",
        event=event
    )


# =====================================================
# DELETE EVENT
# =====================================================

@app.route("/delete-event/<int:event_id>")
def delete_event(event_id):

    if "admin" not in session:

        flash("Please log in as admin.", "danger")
        return redirect(url_for("admin"))

    conn = get_db_connection()
    cursor = conn.cursor()

    # Delete event registrations first
    cursor.execute("""
        DELETE FROM registrations
        WHERE event_id = ?
    """, (event_id,))

    cursor.execute("""
        DELETE FROM events
        WHERE id = ?
    """, (event_id,))

    conn.commit()
    conn.close()

    flash("Event deleted successfully!", "success")

    return redirect(url_for("dashboard"))


# =====================================================
# VIEW PARTICIPANTS
# =====================================================

@app.route("/participants")
def participants():

    if "admin" not in session:

        flash("Please log in as admin.", "danger")
        return redirect(url_for("admin"))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            registrations.id,
            users.name,
            users.email,
            events.title,
            events.date
        FROM registrations
        INNER JOIN users
            ON registrations.user_id = users.id
        INNER JOIN events
            ON registrations.event_id = events.id
        ORDER BY events.date ASC, users.name ASC
    """)

    participant_list = cursor.fetchall()

    conn.close()

    return render_template(
        "participants.html",
        participants=participant_list
    )


# =====================================================
# USER AND ADMIN LOGOUT
# =====================================================

@app.route("/logout")
def logout():

    session.clear()

    flash("Logged out successfully!", "success")

    return redirect(url_for("home"))


# =====================================================
# RUN APPLICATION
# =====================================================

if __name__ == "__main__":

    app.run(debug=True)