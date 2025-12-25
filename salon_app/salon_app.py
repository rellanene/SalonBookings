from flask import Flask, render_template, request, redirect, url_for
import mysql.connector
from flask import session, flash

import os
from flask import Flask, render_template, request, redirect, url_for, flash
from werkzeug.utils import secure_filename

UPLOAD_FOLDER = "static/uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.secret_key = "secret123"


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route("/gallery")
def gallery():
    images = os.listdir(app.config["UPLOAD_FOLDER"])
    return render_template("gallery.html", images=images)


app = Flask(__name__)

# MySQL connection config
db_config = {
    "host": "localhost",
    "user": "root",
    "password": "Clement-88",
    "database": "salon_db"
}


def get_db_connection():
    return mysql.connector.connect(**db_config)


@app.route("/")
def index():
    hairstyles = [
        {"name": "Braids", "price": "R300"},
        {"name": "Cornrows", "price": "R250"},
        {"name": "Weave", "price": "R400"},
        {"name": "Fade Cut", "price": "R150"},
        {"name": "Natural Styling", "price": "R200"}
    ]
    return render_template("index.html", hairstyles=hairstyles)

@app.route("/admin/upload")
def upload_page():
    return render_template("upload_photo.html")



@app.route("/upload-photo", methods=["POST"])
def upload_photo():
    if "photo" not in request.files:
        flash("No file selected")
        return redirect(url_for("admin"))

    file = request.files["photo"]

    if file.filename == "":
        flash("No file selected")
        return redirect(url_for("admin"))

    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
        flash("Photo uploaded successfully")
    else:
        flash("Invalid file type")

    return redirect(url_for("admin"))


@app.route("/edit/<int:booking_id>", methods=["GET", "POST"])
def edit_booking(booking_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # WHEN FORM IS SUBMITTED
    if request.method == "POST":
        hairstyle = request.form["hairstyle"]
        date = request.form["date"]
        time = request.form["time"]

        try:
            cursor.execute("""
                UPDATE appointments
                SET hairstyle=%s, date=%s, time=%s
                WHERE id=%s
            """, (hairstyle, date, time, booking_id))

            conn.commit()   # ✅ THIS SAVES TO MYSQL

        except Exception as e:
            conn.rollback()
            print("Update error:", e)

        finally:
            cursor.close()
            conn.close()

        return redirect(url_for("admin"))

    # WHEN PAGE IS OPENED
    cursor.execute("SELECT * FROM appointments WHERE id=%s", (booking_id,))
    booking = cursor.fetchone()

    cursor.close()
    conn.close()

    return render_template("edit.html", booking=booking)



@app.route("/delete/<int:booking_id>")
def delete_booking(booking_id):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM appointments WHERE id=%s", (booking_id,))
    conn.commit()

    cursor.close()
    conn.close()

    return redirect(url_for("admin"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT * FROM admins
            WHERE username=%s AND password=%s
        """, (username, password))

        admin = cursor.fetchone()
        cursor.close()
        conn.close()

        if admin:
            session["admin_logged_in"] = True
            return redirect(url_for("admin"))
        else:
            flash("❌ Invalid login details")

    return render_template("login.html")




@app.route("/book/<style>", methods=["GET", "POST"])
def book(style):
    if request.method == "POST":
        name = request.form["name"]
        phone = request.form["phone"]
        date = request.form["date"]
        time = request.form["time"]

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO appointments (name, phone, hairstyle, date, time) VALUES (%s, %s, %s, %s, %s)",
                (name, phone, style, date, time)
            )
            conn.commit()

            reservation_number = cursor.lastrowid  # ✅ Get generated booking ID

        except Exception as e:
            conn.rollback()
            print("Booking error:", e)
            reservation_number = None
        finally:
            cursor.close()
            conn.close()

        return render_template("success.html", reservation_number=reservation_number)

    return render_template("book.html", style=style)



from mysql.connector import Error
from flask import flash

app.secret_key = "secret123"  # required for flash messages


@app.route("/submit", methods=["POST"])
def submit():
    name = request.form["name"]
    phone = request.form["phone"]
    hairstyle = request.form["hairstyle"]
    date = request.form["date"]
    time = request.form["time"]

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO appointments (name, phone, hairstyle, date, time)
            VALUES (%s, %s, %s, %s, %s)
        """, (name, phone, hairstyle, date, time))

        conn.commit()

    except Error as e:
        # MySQL duplicate booking error
        if e.errno == 1062:
            flash("❌ This time slot is already booked. Please choose another.")
            return redirect(url_for("book", style=hairstyle))
        else:
            raise e

    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("success"))



@app.route("/success")
def success():
    return render_template("success.html")

from functools import wraps

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# Admin view to confirm saving
@app.route("/admin")
@admin_required
def admin():
    date_filter = request.args.get("date")  # Get date from query string
    conn = get_db_connection()
    cursor = conn.cursor()

    if date_filter:
        cursor.execute("SELECT * FROM appointments WHERE date = %s ORDER BY time", (date_filter,))
    else:
        cursor.execute("SELECT * FROM appointments ORDER BY date, time")

    bookings = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template("admin.html", bookings=bookings)




if __name__ == "__main__":
    app.run(debug=True)
