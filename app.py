import os
from datetime import datetime
from io import BytesIO

import pandas as pd
from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads", "gallery")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-key")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'busa.db')}"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

db = SQLAlchemy(app)


class Member(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(150), nullable=False)
    registration_number = db.Column(db.String(80), nullable=False, unique=True)
    year_of_study = db.Column(db.String(30), nullable=False)
    county = db.Column(db.String(80), nullable=False)
    phone_number = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Announcement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class GalleryImage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    caption = db.Column(db.Text, nullable=True)
    filename = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class AdminUser(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)



def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.context_processor
def inject_now():
    return {"now": datetime.utcnow()}


@app.route("/")
def home():
    total_members = Member.query.count()
    total_counties = db.session.query(Member.county).distinct().count()
    total_announcements = Announcement.query.count()
    total_gallery = GalleryImage.query.count()
    latest_announcements = Announcement.query.order_by(Announcement.created_at.desc()).limit(3).all()
    recent_gallery = GalleryImage.query.order_by(GalleryImage.created_at.desc()).limit(6).all()
    return render_template(
        "index.html",
        stats={
            "members": total_members,
            "counties": total_counties,
            "announcements": total_announcements,
            "gallery": total_gallery,
        },
        latest_announcements=latest_announcements,
        recent_gallery=recent_gallery,
    )


@app.route("/register", methods=["POST"])
def register_member():
    full_name = request.form.get("full_name", "").strip()
    registration_number = request.form.get("registration_number", "").strip().upper()
    year_of_study = request.form.get("year_of_study", "").strip()
    county = request.form.get("county", "").strip()
    phone_number = request.form.get("phone_number", "").strip()

    if not all([full_name, registration_number, year_of_study, county, phone_number]):
        flash("Please fill in all registration fields.", "danger")
        return redirect(url_for("home"))

    existing = Member.query.filter_by(registration_number=registration_number).first()
    if existing:
        flash("That registration number is already registered.", "warning")
        return redirect(url_for("home"))

    member = Member(
        full_name=full_name,
        registration_number=registration_number,
        year_of_study=year_of_study,
        county=county,
        phone_number=phone_number,
    )
    db.session.add(member)
    db.session.commit()
    flash("Registration submitted successfully. Welcome to the association.", "success")
    return redirect(url_for("home"))


@app.route("/announcements")
def announcements_page():
    announcements = Announcement.query.order_by(Announcement.created_at.desc()).all()
    return render_template("announcements.html", announcements=announcements)


@app.route("/gallery")
def gallery_page():
    images = GalleryImage.query.order_by(GalleryImage.created_at.desc()).all()
    return render_template("gallery.html", images=images)


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        admin = AdminUser.query.filter_by(username=username).first()
        if admin and check_password_hash(admin.password_hash, password):
            session["admin_id"] = admin.id
            session["admin_username"] = admin.username
            flash("Login successful.", "success")
            return redirect(url_for("admin_dashboard"))
        flash("Invalid admin credentials.", "danger")
    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for("admin_login"))



def admin_required():
    return "admin_id" in session


@app.route("/admin")
def admin_dashboard():
    if not admin_required():
        return redirect(url_for("admin_login"))

    search = request.args.get("search", "").strip()
    year = request.args.get("year", "").strip()

    query = Member.query
    if search:
        search_like = f"%{search}%"
        query = query.filter(
            db.or_(
                Member.full_name.ilike(search_like),
                Member.registration_number.ilike(search_like),
                Member.county.ilike(search_like),
                Member.phone_number.ilike(search_like),
            )
        )
    if year:
        query = query.filter_by(year_of_study=year)

    members = query.order_by(Member.created_at.desc()).all()
    announcements = Announcement.query.order_by(Announcement.created_at.desc()).limit(5).all()
    images = GalleryImage.query.order_by(GalleryImage.created_at.desc()).limit(8).all()

    return render_template(
        "admin_dashboard.html",
        members=members,
        announcements=announcements,
        images=images,
        filters={"search": search, "year": year},
        totals={
            "members": Member.query.count(),
            "counties": db.session.query(Member.county).distinct().count(),
            "announcements": Announcement.query.count(),
            "gallery": GalleryImage.query.count(),
        },
    )


@app.route("/admin/announcement", methods=["POST"])
def create_announcement():
    if not admin_required():
        return redirect(url_for("admin_login"))

    title = request.form.get("title", "").strip()
    message = request.form.get("message", "").strip()
    if not title or not message:
        flash("Announcement title and message are required.", "danger")
        return redirect(url_for("admin_dashboard"))

    announcement = Announcement(title=title, message=message)
    db.session.add(announcement)
    db.session.commit()
    flash(
        "Announcement published successfully. All members can now view it on the website.",
        "success",
    )
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/gallery/upload", methods=["POST"])
def upload_gallery_image():
    if not admin_required():
        return redirect(url_for("admin_login"))

    title = request.form.get("title", "").strip()
    caption = request.form.get("caption", "").strip()
    file = request.files.get("image")

    if not title or not file or file.filename == "":
        flash("Please provide an image title and choose a photo file.", "danger")
        return redirect(url_for("admin_dashboard"))

    if not allowed_file(file.filename):
        flash("Unsupported file type. Upload PNG, JPG, JPEG, WEBP, or GIF.", "danger")
        return redirect(url_for("admin_dashboard"))

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    filename = secure_filename(file.filename)
    timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    final_name = f"{timestamp}_{filename}"
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], final_name)
    file.save(filepath)

    image = GalleryImage(title=title, caption=caption, filename=final_name)
    db.session.add(image)
    db.session.commit()
    flash("Gallery image uploaded successfully.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/export/members")
def export_members_excel():
    if not admin_required():
        return redirect(url_for("admin_login"))

    members = Member.query.order_by(Member.created_at.desc()).all()
    data = [
        {
            "Full Name": m.full_name,
            "Registration Number": m.registration_number,
            "Year of Study": m.year_of_study,
            "County": m.county,
            "Phone Number": m.phone_number,
            "Registered At": m.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        }
        for m in members
    ]

    df = pd.DataFrame(data)
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Members")
    output.seek(0)

    return send_file(
        output,
        as_attachment=True,
        download_name="busa_members.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.route("/admin/member/<int:member_id>/delete", methods=["POST"])
def delete_member(member_id: int):
    if not admin_required():
        return redirect(url_for("admin_login"))
    member = Member.query.get_or_404(member_id)
    db.session.delete(member)
    db.session.commit()
    flash("Member deleted successfully.", "info")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/gallery/<int:image_id>/delete", methods=["POST"])
def delete_gallery_image(image_id: int):
    if not admin_required():
        return redirect(url_for("admin_login"))
    image = GalleryImage.query.get_or_404(image_id)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], image.filename)
    if os.path.exists(filepath):
        os.remove(filepath)
    db.session.delete(image)
    db.session.commit()
    flash("Gallery image deleted successfully.", "info")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/announcement/<int:announcement_id>/delete", methods=["POST"])
def delete_announcement(announcement_id: int):
    if not admin_required():
        return redirect(url_for("admin_login"))
    announcement = Announcement.query.get_or_404(announcement_id)
    db.session.delete(announcement)
    db.session.commit()
    flash("Announcement deleted successfully.", "info")
    return redirect(url_for("admin_dashboard"))



def seed_admin() -> None:
    username = os.environ.get("ADMIN_USERNAME", "admin")
    password = os.environ.get("ADMIN_PASSWORD", "admin123")
    admin = AdminUser.query.filter_by(username=username).first()
    if not admin:
        admin = AdminUser(username=username, password_hash=generate_password_hash(password))
        db.session.add(admin)
        db.session.commit()


with app.app_context():
    db.create_all()
    seed_admin()


if __name__ == "__main__":
    app.run(debug=True)
