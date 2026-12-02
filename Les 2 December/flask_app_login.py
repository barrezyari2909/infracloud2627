from flask import Flask, render_template, request
import sqlite3
import hashlib

app = Flask(__name__)
DB_NAME = "user.db"


def get_db():
    return sqlite3.connect(DB_NAME)


def init_db():
    """
    Initialize database and tables if they do not exist.
    This makes the application robust for first run,
    Docker containers, CI/CD pipelines, etc.
    """
    db = get_db()
    c = db.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS USER_PLAIN (
            USERNAME TEXT PRIMARY KEY,
            PASSWORD TEXT NOT NULL
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS USER_HASH (
            USERNAME TEXT PRIMARY KEY,
            HASH TEXT NOT NULL
        )
    """)

    db.commit()
    db.close()


@app.route("/delete/all", methods=["GET", "POST", "DELETE"])
def delete_all():
    # A browser that opens a URL manually always sends an HTTP GET request.
    # Using GET for destructive actions is not RESTful and is insecure,
    # but it is deliberately allowed here for testing purposes.
    db = get_db()
    c = db.cursor()

    c.execute("DELETE FROM USER_PLAIN")
    c.execute("DELETE FROM USER_HASH")

    db.commit()
    db.close()
    return "All test records deleted\n"


# ==================================================
# V1 — PLAINTEXT PASSWORDS (INSECURE, EDUCATIONAL)
# ==================================================

@app.route("/signup/v1", methods=["GET", "POST"])
def signup_v1():
    if request.method == "GET":
        return render_template("signup_v1.html", version="V1")

    db = get_db()
    c = db.cursor()

    try:
        c.execute(
            "INSERT INTO USER_PLAIN (USERNAME, PASSWORD) VALUES (?, ?)",
            (request.form["username"], request.form["password"]),
        )
        db.commit()
        return "V1 signup successful (plaintext password)\n"

    except sqlite3.IntegrityError:
        return "Username already exists\n"

    finally:
        db.close()


def verify_plain(username, password):
    db = get_db()
    c = db.cursor()

    c.execute(
        "SELECT PASSWORD FROM USER_PLAIN WHERE USERNAME = ?",
        (username,),
    )
    record = c.fetchone()
    db.close()

    return record is not None and record[0] == password


@app.route("/login/v1", methods=["GET", "POST"])
def login_v1():
    if request.method == "GET":
        return render_template("login.html", version="V1")

    if verify_plain(request.form["username"], request.form["password"]):
        return "V1 login successful (insecure)\n"

    return "Invalid username or password\n"


# ==================================================
# V2 — HASHED PASSWORDS (SECURE)
# ==================================================

@app.route("/signup/v2", methods=["GET", "POST"])
def signup_v2():
    if request.method == "GET":
        return render_template("signup.html", version="V2")

    db = get_db()
    c = db.cursor()

    try:
        password_hash = hashlib.sha256(
            request.form["password"].encode()
        ).hexdigest()

        c.execute(
            "INSERT INTO USER_HASH (USERNAME, HASH) VALUES (?, ?)",
            (request.form["username"], password_hash),
        )
        db.commit()
        return "V2 signup successful (hashed password)\n"

    except sqlite3.IntegrityError:
        return "Username already exists\n"

    finally:
        db.close()


def verify_hash(username, password):
    db = get_db()
    c = db.cursor()

    c.execute(
        "SELECT HASH FROM USER_HASH WHERE USERNAME = ?",
        (username,),
    )
    record = c.fetchone()
    db.close()

    if not record:
        return False

    return record[0] == hashlib.sha256(password.encode()).hexdigest()


@app.route("/login/v2", methods=["GET", "POST"])
def login_v2():
    if request.method == "GET":
        return render_template("login.html", version="V2")

    if verify_hash(request.form["username"], request.form["password"]):
        return "V2 login successful (secure)\n"

    return "Invalid username or password\n"

@app.route("/update", methods=["GET"])
def update_page():
    return render_template("update.html")

@app.route("/update/<version>", methods=["POST"])
def update_password(version):
    if version not in("v1", "v2"):
        return "Unknown version\n", 404

    username = request.form["username"]
    old_pw = request.form["old_password"]
    new_pw = request.form["new_password"]

    if version == "v1":
        if not verify_plain(username, old_pw):
            return "Invalid username or current password\n", 401
        with get_db() as db:
            db.execute(
                "UPDATE USER_PLAIN SET PASSWORD = ? WHERE USERNAME = ?",
                (new_pw, username),
            )
        return "V1 password updated"

    if not verify_hash(username, old_pw):
        return "Invalid username or current password\n", 401

    new_hash = hashlib.sha256(new_pw.encode()).hexdigest()
    with get_db() as db:
        db.execute(
            "UPDATE USER_HASH SET HASH = ? WHERE USERNAME = ?",
            (new_hash, username)
        )
    return("V2 password updated\n")


# --------------------------------------------------
# HOME -> LOGIN
# --------------------------------------------------
@app.route("/")
def home():
    return render_template("login.html", version="V1")


# --------------------------------------------------
# MAIN
# --------------------------------------------------
if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5555)