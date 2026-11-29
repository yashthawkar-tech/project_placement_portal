from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session
)

from flask_sqlalchemy import SQLAlchemy
from functools import wraps
from datetime import datetime
from sqlalchemy import or_
import os


# ----------------------------------
# FLASK APPLICATION CONFIGURATION
# ----------------------------------

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "placement-portal-secret-key"
)

app.config["SQLALCHEMY_DATABASE_URI"] = (
    "sqlite:///placement_portal.db"
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# ----------------------------------
# STUDENT DATABASE MODEL
# ----------------------------------

class Student(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    full_name = db.Column(
        db.String(120),
        nullable=False
    )

    enrollment = db.Column(
        db.String(40),
        unique=True,
        nullable=False
    )

    passout_year = db.Column(
        db.Integer,
        nullable=False
    )

    email = db.Column(
        db.String(120),
        nullable=False
    )

    mobile = db.Column(
        db.String(15),
        nullable=False
    )

    linkedin = db.Column(
        db.String(250)
    )

    status = db.Column(
        db.String(80),
        nullable=False
    )

    company = db.Column(
        db.String(150)
    )

    job_role = db.Column(
        db.String(120)
    )

    package_lpa = db.Column(
        db.Float
    )

    college = db.Column(
        db.String(180)
    )

    course = db.Column(
        db.String(120)
    )

    remarks = db.Column(
        db.Text
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )


# ----------------------------------
# SUCCESS STORY DATABASE MODEL
# ----------------------------------

class SuccessStory(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    student_name = db.Column(
        db.String(120),
        nullable=False
    )

    batch = db.Column(
        db.Integer,
        nullable=False
    )

    headline = db.Column(
        db.String(180),
        nullable=False
    )

    details = db.Column(
        db.Text,
        nullable=False
    )

    organization = db.Column(
        db.String(180)
    )


# ----------------------------------
# CREATE DATABASE TABLES
# ----------------------------------

with app.app_context():
    db.create_all()


# ----------------------------------
# ADMIN LOGIN CONFIGURATION
# ----------------------------------

ADMIN_USER = os.environ.get(
    "ADMIN_USER",
    "admin"
)

ADMIN_PASSWORD = os.environ.get(
    "ADMIN_PASSWORD",
    "admin123"
)


# ----------------------------------
# ADMIN LOGIN REQUIRED DECORATOR
# ----------------------------------

def admin_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if not session.get("admin_logged_in"):
            return redirect(
                url_for("admin_login")
            )

        return function(*args, **kwargs)

    return wrapper


# ----------------------------------
# HOME PAGE
# ----------------------------------

@app.route("/")
def home():

    total_students = Student.query.count()

    placed_students = Student.query.filter(
        Student.status.in_([
            "Placed in Industry",
            "Both (Placed + Higher Studies)"
        ])
    ).count()

    higher_studies = Student.query.filter(
        Student.status.in_([
            "Higher Studies",
            "Both (Placed + Higher Studies)"
        ])
    ).count()

    total_stories = SuccessStory.query.count()

    stories = SuccessStory.query.order_by(
        SuccessStory.batch.desc()
    ).limit(4).all()

    return render_template(
        "index.html",
        total_students=total_students,
        placed_students=placed_students,
        higher_studies=higher_studies,
        total_stories=total_stories,
        stories=stories
    )

# ----------------------------------
# PLACEMENT DETAILS FORM
# ----------------------------------

@app.route(
    "/placement-details",
    methods=["GET", "POST"]
)
def placement_details():

    if request.method == "POST":

        form = request.form

        required_fields = [
            "full_name",
            "enrollment",
            "passout_year",
            "email",
            "mobile",
            "status"
        ]

        for field in required_fields:

            if not form.get(field, "").strip():

                flash(
                    "Please complete all required fields.",
                    "error"
                )

                return redirect(
                    url_for("placement_details")
                )

        enrollment_number = form[
            "enrollment"
        ].strip()

        # Find existing student by enrollment
        student = Student.query.filter_by(
            enrollment=enrollment_number
        ).first()

        # Create new student if not found
        if student is None:

            student = Student(
                enrollment=enrollment_number
            )

            db.session.add(student)

        # Update student details
        student.full_name = form[
            "full_name"
        ].strip()

        student.passout_year = int(
            form["passout_year"]
        )

        student.email = form[
            "email"
        ].strip()

        student.mobile = form[
            "mobile"
        ].strip()

        student.linkedin = form.get(
            "linkedin", ""
        ).strip()

        student.status = form[
            "status"
        ]

        student.company = form.get(
            "company", ""
        ).strip()

        student.job_role = form.get(
            "job_role", ""
        ).strip()

        try:

            package = float(
                form.get("package_lpa") or 0
            )

            student.package_lpa = (
                package if package > 0 else None
            )

        except ValueError:

            student.package_lpa = None

        student.college = form.get(
            "college", ""
        ).strip()

        student.course = form.get(
            "course", ""
        ).strip()

        student.remarks = form.get(
            "remarks", ""
        ).strip()

        db.session.commit()

        flash(
            "Placement details saved successfully.",
            "success"
        )

        return redirect(
            url_for("placement_details")
        )

    return render_template(
        "placement_form.html",
        current_year=datetime.now().year
    )


# ----------------------------------
# SUCCESS STORY FORM
# ----------------------------------

@app.route(
    "/success-story",
    methods=["GET", "POST"]
)
def success_story():

    if request.method == "POST":

        form = request.form

        student_name = form.get(
            "student_name", ""
        ).strip()

        headline = form.get(
            "headline", ""
        ).strip()

        details = form.get(
            "details", ""
        ).strip()

        if not student_name or not headline or not details:

            flash(
                "Please fill in all required fields.",
                "error"
            )

            return redirect(
                url_for("success_story")
            )

        story = SuccessStory(
            student_name=student_name,
            batch=int(
                form.get("batch") or datetime.now().year
            ),
            headline=headline,
            details=details,
            organization=form.get(
                "organization", ""
            ).strip()
        )

        db.session.add(story)

        db.session.commit()

        flash(
            "Your success story has been submitted.",
            "success"
        )

        return redirect(
            url_for("success_story")
        )

    return render_template(
        "story_form.html",
        current_year=datetime.now().year
    )


# ----------------------------------
# ALL SUCCESS STORIES
# ----------------------------------

@app.route("/stories")
def stories():
    all_stories = SuccessStory.query.order_by(
        SuccessStory.id.desc()
    ).all()

    return render_template(
        "stories.html",
        stories=all_stories
    )


# ----------------------------------
# ADMIN LOGIN
# ----------------------------------

@app.route(
    "/admin-login",
    methods=["GET", "POST"]
)
def admin_login():

    if request.method == "POST":

        username = request.form.get(
            "username"
        )

        password = request.form.get(
            "password"
        )

        if (
            username == ADMIN_USER
            and password == ADMIN_PASSWORD
        ):

            session["admin_logged_in"] = True

            return redirect(
                url_for("admin_dashboard")
            )

        flash(
            "Incorrect username or password.",
            "error"
        )

    return render_template(
        "admin_login.html"
    )


# ----------------------------------
# ADMIN LOGOUT
# ----------------------------------

@app.route("/admin/logout")
def admin_logout():

    session.clear()

    return redirect(
        url_for("home")
    )


# ----------------------------------
# ADMIN DASHBOARD
# ----------------------------------

@app.route("/admin")
@admin_required
def admin_dashboard():

    search = request.args.get(
        "q", ""
    ).strip()

    year = request.args.get(
        "year", ""
    )

    status = request.args.get(
        "status", ""
    )

    query = Student.query

    # Search by name, enrollment or company
    if search:

        query = query.filter(
            or_(
                Student.full_name.ilike(
                    f"%{search}%"
                ),
                Student.enrollment.ilike(
                    f"%{search}%"
                ),
                Student.company.ilike(
                    f"%{search}%"
                )
            )
        )

    # Filter by passout year
    if year:

        query = query.filter_by(
            passout_year=int(year)
        )

    # Filter by status
    if status:

        query = query.filter_by(
            status=status
        )

    records = query.order_by(
        Student.updated_at.desc()
    ).all()

    years = db.session.query(
        Student.passout_year
    ).distinct().order_by(
        Student.passout_year.desc()
    ).all()

    year_list = [
        item[0] for item in years
    ]

    return render_template(
        "admin.html",
        records=records,
        search=search,
        year=year,
        status=status,
        years=year_list
    )


# ----------------------------------
# DELETE STUDENT RECORD
# ----------------------------------

@app.route(
    "/admin/delete/<int:student_id>",
    methods=["POST"]
)
@admin_required
def delete_student(student_id):

    student = Student.query.get_or_404(
        student_id
    )

    db.session.delete(student)

    db.session.commit()

    flash(
        "Student record deleted successfully.",
        "success"
    )

    return redirect(
        url_for("admin_dashboard")
    )
@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html"),404


# ----------------------------------
# RUN APPLICATION
# ----------------------------------

if __name__ == "__main__":

    app.run(
        debug=True
    )