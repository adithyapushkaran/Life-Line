
from flask import Flask, render_template, request, redirect, session, url_for
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "life_line_local_secret_key"


# Database connection
def get_db():
    return sqlite3.connect("lifeline.db")


# Create Disaster Table
def create_disaster_table():
    conn = get_db()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS disasters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                disaster_type TEXT NOT NULL,
                disaster_date TEXT NOT NULL,
                location TEXT NOT NULL,
                severity TEXT NOT NULL,
                description TEXT
            )
        """)
        conn.commit()
    finally:
        conn.close()


# Create Village Table
def create_village_table():
    conn = get_db()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS villages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                village_name TEXT NOT NULL,
                district TEXT NOT NULL,
                population INTEGER NOT NULL,
                injured_people INTEGER,
                children INTEGER,
                elderly_people INTEGER,
                road_condition TEXT,
                hospital_availability TEXT,
                available_resources TEXT
            )
        """)
        conn.commit()
    finally:
        conn.close()


# Create Hospital Table
def create_hospital_table():
    conn = get_db()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS hospitals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hospital_name TEXT NOT NULL,
                location TEXT NOT NULL,
                available_beds INTEGER,
                emergency_facilities TEXT,
                contact_number TEXT
            )
        """)
        conn.commit()
    finally:
        conn.close()


# Create Resource Table
def create_resource_table():
    conn = get_db()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS resources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                resource_name TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                location TEXT NOT NULL,
                availability TEXT NOT NULL
            )
        """)
        conn.commit()
    finally:
        conn.close()


# Create Rescue Task Table
def create_rescue_task_table():
    conn = get_db()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS rescue_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                village_name TEXT NOT NULL,
                task_description TEXT NOT NULL,
                priority TEXT NOT NULL,
                assigned_team TEXT NOT NULL,
                task_status TEXT DEFAULT 'Pending'
            )
        """)
        conn.commit()
    finally:
        conn.close()


# Create Admin Account
def create_admin():
    conn = get_db()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        """)

        password = generate_password_hash("LifeLine@123")

        conn.execute("""
            INSERT INTO users (username, password)
            VALUES (?, ?)
            ON CONFLICT(username)
            DO UPDATE SET password = excluded.password
        """, ("admin", password))

        conn.commit()
    finally:
        conn.close()


# Welcome Page
@app.route("/")
def home():
    return render_template("welcome.html")


# Admin Login Page
@app.route("/admin-login")
def admin_login():
    if "username" in session:
        return redirect(url_for("dashboard"))

    return render_template("login.html")


# Admin Login Verification
@app.route("/login", methods=["POST"])
def login():
    username = request.form.get("username", "")
    password = request.form.get("password", "")

    conn = get_db()
    try:
        user = conn.execute(
            "SELECT password FROM users WHERE username = ?",
            (username,)
        ).fetchone()
    finally:
        conn.close()

    if user and check_password_hash(user[0], password):
        session["username"] = username
        return redirect(url_for("dashboard"))

    return "Invalid username or password. Please go back and try again."


# Admin Dashboard
@app.route("/dashboard")
def dashboard():
    if "username" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db()
    try:
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM disasters")
        total_disasters = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM villages")
        total_villages = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COALESCE(SUM(injured_people), 0)
            FROM villages
        """)
        total_injured = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COUNT(*) FROM villages
            WHERE available_resources IS NOT NULL
            AND TRIM(available_resources) != ''
        """)
        available_resources = cursor.fetchone()[0]

    finally:
        conn.close()

    return render_template(
        "dashboard.html",
        total_disasters=total_disasters,
        total_villages=total_villages,
        total_injured=total_injured,
        total_resources=available_resources
    )


# Disaster Management
@app.route("/disaster", methods=["GET", "POST"])
def disaster():
    if "username" not in session:
        return redirect(url_for("admin_login"))

    if request.method == "POST":
        disaster_type = request.form.get("disaster_type")
        disaster_date = request.form.get("date")
        location = request.form.get("location")
        severity = request.form.get("severity")
        description = request.form.get("description")

        conn = get_db()
        try:
            conn.execute("""
                INSERT INTO disasters
                (disaster_type, disaster_date, location, severity, description)
                VALUES (?, ?, ?, ?, ?)
            """, (
                disaster_type,
                disaster_date,
                location,
                severity,
                description
            ))
            conn.commit()
        finally:
            conn.close()

        return render_template("success.html")

    return render_template("disaster.html")


# Village Management
@app.route("/village", methods=["GET", "POST"])
def village():
    if "username" not in session:
        return redirect(url_for("admin_login"))

    if request.method == "POST":
        village_name = request.form.get("village_name")
        district = request.form.get("district")
        population = int(request.form.get("population") or 0)
        injured_people = int(request.form.get("injured_people") or 0)
        children = int(request.form.get("children") or 0)
        elderly_people = int(request.form.get("elderly_people") or 0)
        road_condition = request.form.get("road_condition")
        hospital_availability = request.form.get("hospital_availability")
        available_resources = request.form.get("available_resources")

        conn = get_db()
        try:
            conn.execute("""
                INSERT INTO villages
                (village_name, district, population, injured_people,
                children, elderly_people, road_condition,
                hospital_availability, available_resources)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                village_name,
                district,
                population,
                injured_people,
                children,
                elderly_people,
                road_condition,
                hospital_availability,
                available_resources
            ))
            conn.commit()
        finally:
            conn.close()

        return render_template("village_success.html")

    return render_template("village.html")


# View Villages
@app.route("/villages")
def view_villages():
    if "username" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db()
    try:
        villages = conn.execute(
            "SELECT * FROM villages ORDER BY id DESC"
        ).fetchall()
    finally:
        conn.close()

    return render_template("villages.html", villages=villages)


# Edit Village
@app.route("/edit-village/<int:village_id>", methods=["GET", "POST"])
def edit_village(village_id):
    if "username" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db()
    try:
        if request.method == "POST":
            data = (
                request.form["village_name"],
                request.form["district"],
                request.form["population"],
                request.form["injured_people"],
                request.form["children"],
                request.form["elderly_people"],
                request.form["road_condition"],
                request.form["hospital_availability"],
                request.form["available_resources"],
                village_id
            )

            conn.execute("""
                UPDATE villages SET
                village_name=?,
                district=?,
                population=?,
                injured_people=?,
                children=?,
                elderly_people=?,
                road_condition=?,
                hospital_availability=?,
                available_resources=?
                WHERE id=?
            """, data)

            conn.commit()
            return redirect(url_for("view_villages"))

        village = conn.execute(
            "SELECT * FROM villages WHERE id=?",
            (village_id,)
        ).fetchone()

    finally:
        conn.close()

    if village is None:
        return "Village not found", 404

    return render_template("edit_village.html", village=village)


# Delete Village
@app.route("/delete-village/<int:village_id>", methods=["POST"])
def delete_village(village_id):
    if "username" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db()
    try:
        conn.execute(
            "DELETE FROM villages WHERE id=?",
            (village_id,)
        )
        conn.commit()
    finally:
        conn.close()

    return redirect(url_for("view_villages"))


# Hospital Management
@app.route("/hospital", methods=["GET", "POST"])
def hospital():
    if "username" not in session:
        return redirect(url_for("admin_login"))

    if request.method == "POST":
        hospital_name = request.form.get("hospital_name")
        location = request.form.get("location")
        available_beds = request.form.get("available_beds") or 0
        emergency_facilities = request.form.get("emergency_facilities")
        contact_number = request.form.get("contact_number")

        conn = get_db()
        try:
            conn.execute("""
                INSERT INTO hospitals
                (hospital_name, location, available_beds,
                 emergency_facilities, contact_number)
                VALUES (?, ?, ?, ?, ?)
            """, (
                hospital_name,
                location,
                available_beds,
                emergency_facilities,
                contact_number
            ))
            conn.commit()
        finally:
            conn.close()

        return """
            <h2>Hospital Details Saved Successfully!</h2>
            <a href="/dashboard">Back to Dashboard</a>
        """

    return render_template("hospital.html")


# Resource Management
@app.route("/resource", methods=["GET", "POST"])
def resource():
    if "username" not in session:
        return redirect(url_for("admin_login"))

    if request.method == "POST":
        resource_name = request.form.get("resource_name")
        quantity = request.form.get("quantity")
        location = request.form.get("location")
        availability = request.form.get("availability")

        conn = get_db()
        try:
            conn.execute("""
                INSERT INTO resources
                (resource_name, quantity, location, availability)
                VALUES (?, ?, ?, ?)
            """, (resource_name, quantity, location, availability))
            conn.commit()
        finally:
            conn.close()

        return """
            <h2>Resource Added Successfully!</h2>
            <a href="/resource">Add Another Resource</a><br>
            <a href="/dashboard">Back to Dashboard</a>
        """

    return render_template("resource.html")


# View Resources
@app.route("/resources")
def view_resources():
    if "username" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db()
    try:
        resources = conn.execute(
            "SELECT * FROM resources ORDER BY id DESC"
        ).fetchall()
    finally:
        conn.close()

    return render_template("resources.html", resources=resources)


# Edit Resource
@app.route("/edit-resource/<int:resource_id>", methods=["GET", "POST"])
def edit_resource(resource_id):
    if "username" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db()
    try:
        if request.method == "POST":
            resource_name = request.form.get("resource_name")
            quantity = request.form.get("quantity")
            location = request.form.get("location")
            availability = request.form.get("availability")

            conn.execute("""
                UPDATE resources
                SET resource_name = ?, quantity = ?,
                    location = ?, availability = ?
                WHERE id = ?
            """, (
                resource_name,
                quantity,
                location,
                availability,
                resource_id
            ))

            conn.commit()
            return redirect(url_for("view_resources"))

        resource = conn.execute(
            "SELECT * FROM resources WHERE id = ?",
            (resource_id,)
        ).fetchone()

        if resource is None:
            return "Resource not found", 404

        return render_template(
            "edit_resource.html",
            resource=resource
        )

    finally:
        conn.close()


# Delete Resource
@app.route("/delete-resource/<int:resource_id>", methods=["POST"])
def delete_resource(resource_id):
    if "username" not in session:
        return redirect(url_for("admin_login"))

    conn = get_db()
    try:
        conn.execute(
            "DELETE FROM resources WHERE id = ?",
            (resource_id,)
        )
        conn.commit()
    finally:
        conn.close()

    return redirect(url_for("view_resources"))


# Rescue Team Login
@app.route("/rescue-login", methods=["GET", "POST"])
def rescue_login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if username == "rescue" and password == "Rescue@123":
            session["rescue_team"] = username
            return redirect(url_for("rescue_dashboard"))

        return "Invalid Rescue Team Username or Password"

    return render_template("rescue_login.html")


# Rescue Team Dashboard
@app.route("/rescue-dashboard")
def rescue_dashboard():
    if "rescue_team" not in session:
        return redirect(url_for("rescue_login"))

    return render_template("rescue_dashboard.html")


# Rescue Team - View Disasters
@app.route("/rescue-disasters")
def rescue_disasters():
    if "rescue_team" not in session:
        return redirect(url_for("rescue_login"))

    conn = get_db()
    try:
        disasters = conn.execute(
            "SELECT * FROM disasters ORDER BY id DESC"
        ).fetchall()
    finally:
        conn.close()

    return render_template(
        "rescue_disasters.html",
        disasters=disasters
    )


# Rescue Team - View Villages
@app.route("/rescue-villages")
def rescue_villages():
    if "rescue_team" not in session:
        return redirect(url_for("rescue_login"))

    conn = get_db()
    try:
        villages = conn.execute(
            "SELECT * FROM villages ORDER BY id DESC"
        ).fetchall()
    finally:
        conn.close()

    return render_template(
        "rescue_villages.html",
        villages=villages
    )


# Assign Rescue Task - Admin
@app.route("/assign-task", methods=["GET", "POST"])
def assign_task():
    if "username" not in session:
        return redirect(url_for("admin_login"))

    if request.method == "POST":
        village_name = request.form["village_name"]
        task_description = request.form["task_description"]
        priority = request.form["priority"]
        assigned_team = request.form["assigned_team"]

        conn = get_db()
        try:
            conn.execute("""
                INSERT INTO rescue_tasks
                (village_name, task_description, priority, assigned_team)
                VALUES (?, ?, ?, ?)
            """, (
                village_name,
                task_description,
                priority,
                assigned_team
            ))
            conn.commit()
        finally:
            conn.close()

        return """
            <script>
                alert('Rescue Task Assigned Successfully!');
                window.location.href = '/dashboard';
            </script>
        """

    return render_template("assign_task.html")


# Rescue Team - View Assigned Tasks
@app.route("/rescue-tasks")
def rescue_tasks():
    if "rescue_team" not in session:
        return redirect(url_for("rescue_login"))

    team = session["rescue_team"]

    conn = get_db()
    try:
        tasks = conn.execute("""
            SELECT * FROM rescue_tasks
            WHERE assigned_team = ?
            ORDER BY id DESC
        """, (team,)).fetchall()
    finally:
        conn.close()

    return render_template("rescue_tasks.html", tasks=tasks)


# Rescue Team - Update Task Status
@app.route("/update-task-status/<int:task_id>", methods=["POST"])
def update_task_status(task_id):
    if "rescue_team" not in session:
        return redirect(url_for("rescue_login"))

    team = session["rescue_team"]
    task_status = request.form.get("task_status")

    if task_status not in ["Pending", "In Progress", "Completed"]:
        return "Invalid task status", 400

    conn = get_db()
    try:
        cursor = conn.execute("""
            UPDATE rescue_tasks
            SET task_status = ?
            WHERE id = ? AND assigned_team = ?
        """, (task_status, task_id, team))
        conn.commit()

        if cursor.rowcount == 0:
            return "Task not found or not assigned to this team", 404
    finally:
        conn.close()

    return redirect(url_for("rescue_tasks"))


# Rescue Team Logout
@app.route("/rescue-logout")
def rescue_logout():
    session.pop("rescue_team", None)
    return redirect(url_for("rescue_login"))


# Admin Logout
@app.route("/logout")
def logout():
    session.pop("username", None)
    return redirect(url_for("home"))


# Run Application
if __name__ == "__main__":
    create_admin()
    create_disaster_table()
    create_village_table()
    create_hospital_table()
    create_resource_table()
    create_rescue_task_table()

    print(app.url_map)

    app.run(debug=True, use_reloader=False)

