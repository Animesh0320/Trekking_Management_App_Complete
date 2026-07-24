from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.config["SECRET_KEY"] = "simple-secret-key"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///trekking.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    is_blocked = db.Column(db.Boolean, default=False)

class Staff(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    contact = db.Column(db.String(20))
    approved = db.Column(db.Boolean, default=False)
    is_blocked = db.Column(db.Boolean, default=False)

class Trek(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(100), nullable=False)
    difficulty = db.Column(db.String(30), nullable=False)
    duration = db.Column(db.Integer, nullable=False)
    available_slots = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(30), default="Open")
    start_date = db.Column(db.String(20))
    end_date = db.Column(db.String(20))
    staff_id = db.Column(db.Integer, db.ForeignKey("staff.id"), nullable=True)
    staff = db.relationship("Staff", backref="treks")

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    trek_id = db.Column(db.Integer, db.ForeignKey("trek.id"), nullable=False)
    booking_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(30), default="Booked")
    user = db.relationship("User", backref="bookings")
    trek = db.relationship("Trek", backref="bookings")

def role_required(role):
    return session.get("role") == role

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/register/user", methods=["GET","POST"])
def register_user():
    if request.method == "POST":
        if User.query.filter_by(email=request.form["email"]).first():
            flash("Email already registered.")
            return redirect(url_for("register_user"))
        u = User(name=request.form["name"], email=request.form["email"],
                 password=generate_password_hash(request.form["password"]))
        db.session.add(u); db.session.commit()
        flash("User registration successful. Please login.")
        return redirect(url_for("login"))
    return render_template("register.html", role="User")

@app.route("/register/staff", methods=["GET","POST"])
def register_staff():
    if request.method == "POST":
        if Staff.query.filter_by(email=request.form["email"]).first():
            flash("Email already registered.")
            return redirect(url_for("register_staff"))
        s = Staff(name=request.form["name"], email=request.form["email"],
                  password=generate_password_hash(request.form["password"]),
                  contact=request.form.get("contact"))
        db.session.add(s); db.session.commit()
        flash("Staff registration successful. Wait for admin approval.")
        return redirect(url_for("login"))
    return render_template("register.html", role="Staff")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        role, email, password = request.form["role"], request.form["email"], request.form["password"]
        if role == "admin" and email == "admin@trek.com" and password == "admin123":
            session.clear(); session.update({"role":"admin","name":"Admin"})
            return redirect(url_for("admin_dashboard"))
        model = User if role == "user" else Staff
        obj = model.query.filter_by(email=email).first()
        if obj and check_password_hash(obj.password, password):
            if getattr(obj, "is_blocked", False):
                flash("Your account is blocked."); return redirect(url_for("login"))
            if role == "staff" and not obj.approved:
                flash("Your staff account is waiting for admin approval."); return redirect(url_for("login"))
            session.clear(); session.update({"role":role,"id":obj.id,"name":obj.name})
            return redirect(url_for("user_dashboard" if role=="user" else "staff_dashboard"))
        flash("Invalid login details.")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("home"))

@app.route("/admin")
def admin_dashboard():
    if not role_required("admin"): return redirect(url_for("login"))
    return render_template("admin.html", treks=Trek.query.all(), staff=Staff.query.all(),
                           users=User.query.all(), bookings=Booking.query.all())

@app.route("/admin/trek/add", methods=["POST"])
def add_trek():
    if not role_required("admin"): return redirect(url_for("login"))
    t = Trek(name=request.form["name"], location=request.form["location"],
             difficulty=request.form["difficulty"], duration=int(request.form["duration"]),
             available_slots=int(request.form["available_slots"]),
             start_date=request.form["start_date"], end_date=request.form["end_date"])
    db.session.add(t); db.session.commit(); return redirect(url_for("admin_dashboard"))

@app.route("/admin/trek/delete/<int:id>")
def delete_trek(id):
    if not role_required("admin"): return redirect(url_for("login"))
    t=Trek.query.get_or_404(id)
    for b in list(t.bookings): db.session.delete(b)
    db.session.delete(t); db.session.commit(); return redirect(url_for("admin_dashboard"))

@app.route("/admin/staff/approve/<int:id>")
def approve_staff(id):
    if not role_required("admin"): return redirect(url_for("login"))
    s=Staff.query.get_or_404(id); s.approved=True; db.session.commit()
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/staff/block/<int:id>")
def block_staff(id):
    if not role_required("admin"): return redirect(url_for("login"))
    s=Staff.query.get_or_404(id); s.is_blocked=not s.is_blocked; db.session.commit()
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/user/block/<int:id>")
def block_user(id):
    if not role_required("admin"): return redirect(url_for("login"))
    u=User.query.get_or_404(id); u.is_blocked=not u.is_blocked; db.session.commit()
    return redirect(url_for("admin_dashboard"))

@app.route("/admin/assign/<int:trek_id>", methods=["POST"])
def assign_staff(trek_id):
    if not role_required("admin"): return redirect(url_for("login"))
    t=Trek.query.get_or_404(trek_id); t.staff_id=int(request.form["staff_id"]); db.session.commit()
    return redirect(url_for("admin_dashboard"))

@app.route("/user")
def user_dashboard():
    if not role_required("user"): return redirect(url_for("login"))
    q=request.args.get("q","")
    treks=Trek.query.filter((Trek.name.contains(q)) | (Trek.location.contains(q))).all() if q else Trek.query.all()
    bookings=Booking.query.filter_by(user_id=session["id"]).all()
    return render_template("user.html", treks=treks, bookings=bookings)

@app.route("/book/<int:trek_id>")
def book_trek(trek_id):
    if not role_required("user"): return redirect(url_for("login"))
    t=Trek.query.get_or_404(trek_id)
    existing=Booking.query.filter_by(user_id=session["id"], trek_id=trek_id, status="Booked").first()
    if existing: flash("You already booked this trek.")
    elif t.status!="Open" or t.available_slots<=0: flash("Trek is not available.")
    else:
        db.session.add(Booking(user_id=session["id"], trek_id=trek_id))
        t.available_slots-=1; db.session.commit(); flash("Trek booked successfully.")
    return redirect(url_for("user_dashboard"))

@app.route("/cancel/<int:id>")
def cancel_booking(id):
    if not role_required("user"): return redirect(url_for("login"))
    b=Booking.query.get_or_404(id)
    if b.user_id==session["id"] and b.status=="Booked":
        b.status="Cancelled"; b.trek.available_slots+=1; db.session.commit()
    return redirect(url_for("user_dashboard"))

@app.route("/staff")
def staff_dashboard():
    if not role_required("staff"): return redirect(url_for("login"))
    treks=Trek.query.filter_by(staff_id=session["id"]).all()
    return render_template("staff.html", treks=treks)

@app.route("/staff/trek/<int:id>/status", methods=["POST"])
def update_trek_status(id):
    if not role_required("staff"): return redirect(url_for("login"))
    t=Trek.query.get_or_404(id)
    if t.staff_id==session["id"]:
        t.status=request.form["status"]
        t.available_slots=int(request.form["available_slots"])
        db.session.commit()
    return redirect(url_for("staff_dashboard"))

@app.route("/api/treks")
def api_treks():
    return jsonify([{"id":t.id,"name":t.name,"location":t.location,"difficulty":t.difficulty,
                     "slots":t.available_slots,"status":t.status} for t in Trek.query.all()])

@app.route("/api/bookings")
def api_bookings():
    if not role_required("user"): return jsonify({"error":"Login required"}),401
    return jsonify([{"id":b.id,"trek":b.trek.name,"status":b.status} for b in Booking.query.filter_by(user_id=session["id"]).all()])

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)
