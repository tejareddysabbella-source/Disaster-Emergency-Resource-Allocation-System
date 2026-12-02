from flask import (
    Flask,
    jsonify,
    request,
    render_template,
    session,
    redirect,
    url_for
)

from functools import wraps
from werkzeug.security import (
    check_password_hash,
    generate_password_hash
)

import mysql.connector
import os

from dotenv import load_dotenv

from ai_matching import find_matching_resources


# =========================================================
# LOAD ENVIRONMENT VARIABLES
# =========================================================

load_dotenv()


# =========================================================
# CREATE FLASK APPLICATION
# =========================================================

app = Flask(__name__)

app.secret_key = os.getenv(
    "FLASK_SECRET_KEY",
    "change-this-to-a-random-secret-key"
)


# =========================================================
# DATABASE CONNECTION
# =========================================================

def get_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )


# =========================================================
# LOGIN REQUIRED DECORATOR
# =========================================================

def login_required(f):

    @wraps(f)
    def decorated_function(*args, **kwargs):

        if "user_id" not in session:

            if request.path.startswith("/api/"):
                return jsonify({
                    "status": "error",
                    "message": "Please login first."
                }), 401

            return redirect(url_for("login"))

        return f(*args, **kwargs)

    return decorated_function


# =========================================================
# ADMIN REQUIRED DECORATOR
# =========================================================

def admin_required(f):

    @wraps(f)
    def decorated_function(*args, **kwargs):

        if "user_id" not in session:

            if request.path.startswith("/api/"):
                return jsonify({
                    "status": "error",
                    "message": "Please login first."
                }), 401

            return redirect(url_for("login"))

        if session.get("role") != "Admin":

            if request.path.startswith("/api/"):
                return jsonify({
                    "status": "error",
                    "message": "Admin access required."
                }), 403

            return redirect(url_for("dashboard"))

        return f(*args, **kwargs)

    return decorated_function


# =========================================================
# HOME
# =========================================================

@app.route("/")
def home():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if session.get("role") == "Admin":
        return redirect(url_for("admin"))

    return redirect(url_for("dashboard"))


# =========================================================
# LOGIN
# =========================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if "user_id" in session:

        if session.get("role") == "Admin":
            return redirect(url_for("admin"))

        return redirect(url_for("dashboard"))

    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not email or not password:
        return render_template(
            "login.html",
            error="Please enter email and password."
        )

    connection = None
    cursor = None

    try:

        connection = get_connection()

        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT *
            FROM users
            WHERE email = %s
            LIMIT 1
            """,
            (email,)
        )

        user = cursor.fetchone()

        if not user:
            return render_template(
                "login.html",
                error="Invalid email or password."
            )

        # Check account status
        status = user.get("status")

        if status and str(status).lower() != "active":
            return render_template(
                "login.html",
                error="Your account is not active."
            )

        # Get password hash
        stored_hash = user.get("password_hash")

        if not stored_hash:
            stored_hash = user.get("password")

        if not stored_hash:
            return render_template(
                "login.html",
                error="Password configuration error."
            )

        # Check password
        if not check_password_hash(
            stored_hash,
            password
        ):
            return render_template(
                "login.html",
                error="Invalid email or password."
            )

        # Create session
        session["user_id"] = user["user_id"]
        session["name"] = user["name"]
        session["email"] = user["email"]
        session["role"] = user["role"]

        # Role redirection
        if user["role"] == "Admin":
            return redirect(url_for("admin"))

        return redirect(url_for("dashboard"))

    except mysql.connector.Error as error:

        print("LOGIN DATABASE ERROR:", error)

        return render_template(
            "login.html",
            error="Unable to connect to the database."
        )

    except Exception as error:

        print("LOGIN ERROR:", error)

        return render_template(
            "login.html",
            error="Something went wrong during login."
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# =========================================================
# REGISTER NEW USER
# =========================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "GET":
        return render_template("register.html")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    if not name:
        return render_template(
            "register.html",
            error="Please enter your full name."
        )

    if not email:
        return render_template(
            "register.html",
            error="Please enter your email."
        )

    if "@" not in email or "." not in email:
        return render_template(
            "register.html",
            error="Please enter a valid email address."
        )

    if not password:
        return render_template(
            "register.html",
            error="Please enter a password."
        )

    if len(password) < 6:
        return render_template(
            "register.html",
            error="Password must contain at least 6 characters."
        )

    if password != confirm_password:
        return render_template(
            "register.html",
            error="Passwords do not match."
        )

    connection = None
    cursor = None

    try:

        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        # Check duplicate email
        cursor.execute(
            """
            SELECT user_id
            FROM users
            WHERE email = %s
            LIMIT 1
            """,
            (email,)
        )

        existing_user = cursor.fetchone()

        if existing_user:
            return render_template(
                "register.html",
                error="An account with this email already exists."
            )

        # Hash password
        hashed_password = generate_password_hash(password)

        # New users are always Citizens
        cursor.execute(
            """
            INSERT INTO users
            (
                name,
                email,
                password,
                role,
                status
            )
            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s
            )
            """,
            (
                name,
                email,
                hashed_password,
                "Citizen",
                "Active"
            )
        )

        connection.commit()

        return render_template(
            "login.html",
            success="Account created successfully! You can now login."
        )

    except mysql.connector.IntegrityError:

        if connection:
            connection.rollback()

        return render_template(
            "register.html",
            error="This email is already registered."
        )

    except mysql.connector.Error as error:

        if connection:
            connection.rollback()

        print("REGISTRATION DATABASE ERROR:", error)

        return render_template(
            "register.html",
            error="Database error occurred while creating your account."
        )

    except Exception as error:

        if connection:
            connection.rollback()

        print("REGISTRATION ERROR:", error)

        return render_template(
            "register.html",
            error="Something went wrong. Please try again."
        )

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# =========================================================
# ADMIN DASHBOARD
# =========================================================

@app.route("/admin")
@admin_required
def admin():

    return render_template("admin.html")


# =========================================================
# USER DASHBOARD
# =========================================================

@app.route("/dashboard")
@login_required
def dashboard():

    return render_template("dashboard.html")


# =========================================================
# TEST DATABASE
# =========================================================

@app.route("/api/test-db", methods=["GET"])
@login_required
def test_database():

    connection = None
    cursor = None

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("SELECT VERSION()")

        result = cursor.fetchone()

        return jsonify({
            "database": "MySQL",
            "status": "connected",
            "version": result[0]
        })

    except Exception as error:

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# =========================================================
# GET INCIDENTS
# =========================================================
#
# ADMIN:
#     Sees all incidents.
#
# CITIZEN:
#     Sees incidents reported by that citizen.
#
# OFFICER:
#     Sees incidents:
#       1. Reported by the officer
#       OR
#       2. Assigned to the officer through allocations.
#
# This fixes Incident #13 not appearing for Anjali Sharma.
# =========================================================

@app.route("/api/incidents", methods=["GET"])
@login_required
def get_incidents():

    connection = None
    cursor = None

    try:

        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        role = session.get("role")
        user_id = session.get("user_id")

        if role == "Admin":

            cursor.execute(
                """
                SELECT
                    incident_id,
                    incident_type,
                    description,
                    location,
                    latitude,
                    longitude,
                    people_affected,
                    severity,
                    status,
                    reported_by,
                    reported_at
                FROM incidents
                ORDER BY incident_id
                """
            )

        elif role == "Officer":

            cursor.execute(
                """
                SELECT
                    i.incident_id,
                    i.incident_type,
                    i.description,
                    i.location,
                    i.latitude,
                    i.longitude,
                    i.people_affected,
                    i.severity,
                    i.status,
                    i.reported_by,
                    i.reported_at
                FROM incidents i
                WHERE
                    i.reported_by = %s
                    OR EXISTS (
                        SELECT 1
                        FROM allocations a
                        WHERE a.incident_id = i.incident_id
                        AND a.assigned_by = %s
                        AND a.status = 'Assigned'
                    )
                ORDER BY i.incident_id
                """,
                (user_id, user_id)
            )

        else:

            cursor.execute(
                """
                SELECT
                    incident_id,
                    incident_type,
                    description,
                    location,
                    latitude,
                    longitude,
                    people_affected,
                    severity,
                    status,
                    reported_by,
                    reported_at
                FROM incidents
                WHERE reported_by = %s
                ORDER BY incident_id
                """,
                (user_id,)
            )

        incidents = cursor.fetchall()

        return jsonify(incidents)

    except Exception as error:

        print("GET INCIDENTS ERROR:", error)

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# =========================================================
# CREATE NEW INCIDENT
# =========================================================

@app.route("/api/incidents", methods=["POST"])
@login_required
def create_incident():

    connection = None
    cursor = None

    try:

        data = request.get_json()

        if not data:
            return jsonify({
                "status": "error",
                "message": "JSON data is required"
            }), 400

        required_fields = [
            "incident_type",
            "description",
            "location",
            "latitude",
            "longitude",
            "people_affected",
            "severity"
        ]

        for field in required_fields:

            if field not in data:
                return jsonify({
                    "status": "error",
                    "message": f"Missing required field: {field}"
                }), 400

        allowed_types = [
            "Flood",
            "Fire",
            "Accident"
        ]

        if data["incident_type"] not in allowed_types:
            return jsonify({
                "status": "error",
                "message": "Invalid incident type"
            }), 400

        allowed_severity = [
            "Low",
            "Medium",
            "High",
            "Critical"
        ]

        if data["severity"] not in allowed_severity:
            return jsonify({
                "status": "error",
                "message": "Invalid severity"
            }), 400

        latitude = float(data["latitude"])
        longitude = float(data["longitude"])
        people_affected = int(data["people_affected"])

        if latitude < -90 or latitude > 90:
            return jsonify({
                "status": "error",
                "message": "Latitude must be between -90 and 90"
            }), 400

        if longitude < -180 or longitude > 180:
            return jsonify({
                "status": "error",
                "message": "Longitude must be between -180 and 180"
            }), 400

        if people_affected < 0:
            return jsonify({
                "status": "error",
                "message": "People affected cannot be negative"
            }), 400

        connection = get_connection()
        cursor = connection.cursor()

        sql = """
            INSERT INTO incidents
            (
                incident_type,
                description,
                location,
                latitude,
                longitude,
                people_affected,
                severity,
                status,
                reported_by
            )
            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                'Pending',
                %s
            )
        """

        values = (
            data["incident_type"],
            data["description"],
            data["location"],
            latitude,
            longitude,
            people_affected,
            data["severity"],
            session["user_id"]
        )

        cursor.execute(sql, values)

        connection.commit()

        incident_id = cursor.lastrowid

        return jsonify({
            "status": "success",
            "message": "Incident created successfully",
            "incident_id": incident_id
        }), 201

    except ValueError:

        if connection:
            connection.rollback()

        return jsonify({
            "status": "error",
            "message":
                "Latitude, longitude and people affected must contain valid numbers"
        }), 400

    except Exception as error:

        if connection:
            connection.rollback()

        print("CREATE INCIDENT ERROR:", error)

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# =========================================================
# GET ALL RESOURCES
# =========================================================

@app.route("/api/resources", methods=["GET"])
@login_required
def get_resources():

    connection = None
    cursor = None

    try:

        connection = get_connection()

        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                resource_id,
                resource_name,
                resource_type,
                location,
                latitude,
                longitude,
                capacity,
                status
            FROM resources
            ORDER BY resource_id
            """
        )

        resources = cursor.fetchall()

        return jsonify(resources)

    except Exception as error:

        print("GET RESOURCES ERROR:", error)

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# =========================================================
# CREATE NEW RESOURCE
# ADMIN ONLY
# =========================================================

@app.route("/api/resources", methods=["POST"])
@admin_required
def create_resource():

    connection = None
    cursor = None

    try:

        data = request.get_json()

        if not data:
            return jsonify({
                "status": "error",
                "message": "JSON data is required"
            }), 400

        required_fields = [
            "resource_name",
            "resource_type",
            "location",
            "latitude",
            "longitude",
            "capacity",
            "status"
        ]

        for field in required_fields:

            if field not in data:
                return jsonify({
                    "status": "error",
                    "message": f"Missing required field: {field}"
                }), 400

        resource_name = str(
            data["resource_name"]
        ).strip()

        resource_type = str(
            data["resource_type"]
        ).strip()

        location = str(
            data["location"]
        ).strip()

        latitude = float(data["latitude"])
        longitude = float(data["longitude"])
        capacity = int(data["capacity"])

        status = str(
            data["status"]
        ).strip()

        if not resource_name:
            return jsonify({
                "status": "error",
                "message": "Resource name cannot be empty"
            }), 400

        if not location:
            return jsonify({
                "status": "error",
                "message": "Location cannot be empty"
            }), 400

        allowed_resource_types = [
            "Rescue Boat",
            "Fire Engine",
            "Ambulance",
            "Rescue Team"
        ]

        if resource_type not in allowed_resource_types:
            return jsonify({
                "status": "error",
                "message": "Invalid resource type"
            }), 400

        allowed_statuses = [
            "Available",
            "Assigned",
            "Busy",
            "Maintenance"
        ]

        if status not in allowed_statuses:
            return jsonify({
                "status": "error",
                "message": "Invalid resource status"
            }), 400

        if latitude < -90 or latitude > 90:
            return jsonify({
                "status": "error",
                "message": "Latitude must be between -90 and 90"
            }), 400

        if longitude < -180 or longitude > 180:
            return jsonify({
                "status": "error",
                "message": "Longitude must be between -180 and 180"
            }), 400

        if capacity <= 0:
            return jsonify({
                "status": "error",
                "message": "Capacity must be greater than 0"
            }), 400

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO resources
            (
                resource_name,
                resource_type,
                location,
                latitude,
                longitude,
                capacity,
                status
            )
            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
            """,
            (
                resource_name,
                resource_type,
                location,
                latitude,
                longitude,
                capacity,
                status
            )
        )

        connection.commit()

        resource_id = cursor.lastrowid

        return jsonify({
            "status": "success",
            "message": "Resource added successfully",
            "resource_id": resource_id
        }), 201

    except ValueError:

        if connection:
            connection.rollback()

        return jsonify({
            "status": "error",
            "message":
                "Latitude, longitude and capacity must contain valid numbers"
        }), 400

    except Exception as error:

        if connection:
            connection.rollback()

        print("CREATE RESOURCE ERROR:", error)

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# =========================================================
# UPDATE RESOURCE STATUS
# ADMIN ONLY
# =========================================================

@app.route(
    "/api/resources/<int:resource_id>/status",
    methods=["PUT"]
)
@admin_required
def update_resource_status(resource_id):

    connection = None
    cursor = None

    try:

        data = request.get_json()

        if not data or "status" not in data:
            return jsonify({
                "status": "error",
                "message": "Status is required"
            }), 400

        new_status = str(
            data["status"]
        ).strip()

        allowed_statuses = [
            "Available",
            "Busy",
            "Maintenance"
        ]

        if new_status not in allowed_statuses:
            return jsonify({
                "status": "error",
                "message":
                    "Invalid status. Allowed values are Available, Busy and Maintenance"
            }), 400

        connection = get_connection()

        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                resource_id,
                resource_name,
                resource_type,
                status
            FROM resources
            WHERE resource_id = %s
            """,
            (resource_id,)
        )

        resource = cursor.fetchone()

        if not resource:
            return jsonify({
                "status": "error",
                "message": "Resource not found"
            }), 404

        if resource["status"] == "Assigned":
            return jsonify({
                "status": "error",
                "message":
                    "Assigned resources cannot be manually changed. They are controlled by the allocation system."
            }), 409

        cursor.execute(
            """
            UPDATE resources
            SET status = %s
            WHERE resource_id = %s
            """,
            (
                new_status,
                resource_id
            )
        )

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Resource status updated successfully",
            "resource_id": resource_id,
            "resource_name": resource["resource_name"],
            "old_status": resource["status"],
            "new_status": new_status
        })

    except Exception as error:

        if connection:
            connection.rollback()

        print("UPDATE RESOURCE STATUS ERROR:", error)

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# =========================================================
# AI RESOURCE MATCHING
# =========================================================

@app.route(
    "/api/match/<int:incident_id>",
    methods=["GET"]
)
@login_required
def match_incident(incident_id):

    connection = None
    cursor = None

    try:

        connection = get_connection()

        cursor = connection.cursor(dictionary=True)

        # Get incident
        cursor.execute(
            """
            SELECT
                incident_id,
                incident_type,
                description,
                location,
                latitude,
                longitude,
                people_affected,
                severity,
                status,
                reported_by
            FROM incidents
            WHERE incident_id = %s
            """,
            (incident_id,)
        )

        incident = cursor.fetchone()

        if not incident:
            return jsonify({
                "status": "error",
                "message": "Incident not found"
            }), 404

        # -------------------------------------------------
        # ACCESS CONTROL
        # -------------------------------------------------

        role = session.get("role")
        user_id = session.get("user_id")

        if role == "Citizen":

            if incident["reported_by"] != user_id:
                return jsonify({
                    "status": "error",
                    "message":
                        "You are not allowed to access this incident."
                }), 403

        elif role == "Officer":

            cursor.execute(
                """
                SELECT allocation_id
                FROM allocations
                WHERE incident_id = %s
                AND assigned_by = %s
                AND status = 'Assigned'
                LIMIT 1
                """,
                (
                    incident_id,
                    user_id
                )
            )

            officer_assignment = cursor.fetchone()

            if (
                incident["reported_by"] != user_id
                and not officer_assignment
            ):
                return jsonify({
                    "status": "error",
                    "message":
                        "You are not allowed to access this incident."
                }), 403

        # Admin can access all incidents.

        # -------------------------------------------------
        # RESOURCE SELECTION
        # -------------------------------------------------

        if incident["status"] == "Assigned":

            cursor.execute(
                """
                SELECT
                    r.resource_id,
                    r.resource_name,
                    r.resource_type,
                    r.location,
                    r.latitude,
                    r.longitude,
                    r.capacity,
                    r.status
                FROM allocations a
                INNER JOIN resources r
                    ON a.resource_id = r.resource_id
                WHERE a.incident_id = %s
                AND a.status = 'Assigned'
                ORDER BY a.allocation_id DESC
                LIMIT 1
                """,
                (incident_id,)
            )

            assigned_resource = cursor.fetchone()

            if assigned_resource:
                resources = [assigned_resource]

            else:

                cursor.execute(
                    """
                    SELECT
                        resource_id,
                        resource_name,
                        resource_type,
                        location,
                        latitude,
                        longitude,
                        capacity,
                        status
                    FROM resources
                    WHERE status = 'Available'
                    """
                )

                resources = cursor.fetchall()

        else:

            cursor.execute(
                """
                SELECT
                    resource_id,
                    resource_name,
                    resource_type,
                    location,
                    latitude,
                    longitude,
                    capacity,
                    status
                FROM resources
                WHERE status = 'Available'
                """
            )

            resources = cursor.fetchall()

        # -------------------------------------------------
        # RUN AI MATCHING
        # -------------------------------------------------

        ranked_resources = find_matching_resources(
            incident,
            resources
        )

        # -------------------------------------------------
        # NO SUITABLE RESOURCE
        # -------------------------------------------------

        if not ranked_resources:

            return jsonify({
                "status": "success",

                "incident": {
                    "incident_id": incident["incident_id"],
                    "incident_type": incident["incident_type"],
                    "location": incident["location"],
                    "people_affected": incident["people_affected"],
                    "severity": incident["severity"],
                    "status": incident["status"]
                },

                "recommendation": None,
                "ranked_resources": [],

                "ai_prediction": "Not Suitable",
                "ai_confidence": 0,
                "matching_score": 0,
                "final_score": 0,

                "message": "No suitable resource available"
            })

        # -------------------------------------------------
        # BEST RESOURCE
        # -------------------------------------------------

        best_resource = ranked_resources[0]

        required_resource = {
            "Flood": "Rescue Boat",
            "Fire": "Fire Engine",
            "Accident": "Ambulance"
        }

        required_type = required_resource.get(
            incident["incident_type"]
        )

        # -------------------------------------------------
        # AI VALUES
        # -------------------------------------------------

        ai_prediction = best_resource.get(
            "ai_prediction",
            "Suitable"
        )

        ai_confidence = best_resource.get(
            "ai_confidence",
            0
        )

        matching_score = best_resource.get(
            "matching_score",
            best_resource.get("score", 0)
        )

        final_score = best_resource.get(
            "final_score",
            matching_score
        )

        # -------------------------------------------------
        # RETURN COMPLETE AI RESULT
        # -------------------------------------------------

        return jsonify({

            "status": "success",

            "incident": {
                "incident_id": incident["incident_id"],
                "incident_type": incident["incident_type"],
                "location": incident["location"],
                "people_affected": incident["people_affected"],
                "severity": incident["severity"],
                "status": incident["status"]
            },

            "required_resource": {
                "type": required_type
            },

            "recommendation": {
                **best_resource,
                "ai_prediction": ai_prediction,
                "ai_confidence": ai_confidence,
                "matching_score": matching_score,
                "final_score": final_score
            },

            "ai_prediction": ai_prediction,
            "ai_confidence": ai_confidence,
            "matching_score": matching_score,
            "final_score": final_score,

            "ranked_resources": ranked_resources
        })

    except Exception as error:

        print("AI MATCH ERROR:", error)

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# =========================================================
# AI-BASED RESOURCE ALLOCATION
# ADMIN ONLY
# =========================================================

@app.route(
    "/api/allocate",
    methods=["POST"]
)
@admin_required
def allocate_resource():

    connection = None
    cursor = None

    try:

        data = request.get_json()

        if not data:
            return jsonify({
                "status": "error",
                "message": "JSON data is required"
            }), 400

        required_fields = [
            "incident_id",
            "resource_id",
            "officer_id"
        ]

        for field in required_fields:

            if field not in data:
                return jsonify({
                    "status": "error",
                    "message": f"Missing required field: {field}"
                }), 400

        incident_id = int(data["incident_id"])
        resource_id = int(data["resource_id"])
        officer_id = int(data["officer_id"])

        connection = get_connection()

        cursor = connection.cursor(dictionary=True)

        # Check officer
        cursor.execute(
            """
            SELECT
                user_id,
                name,
                role,
                status
            FROM users
            WHERE user_id = %s
            """,
            (officer_id,)
        )

        officer = cursor.fetchone()

        if not officer:
            return jsonify({
                "status": "error",
                "message": "Officer not found"
            }), 404

        if officer["role"] != "Officer":
            return jsonify({
                "status": "error",
                "message": "Selected user is not an Officer"
            }), 400

        if officer["status"] != "Active":
            return jsonify({
                "status": "error",
                "message":
                    "Selected Officer account is not active"
            }), 400

        # Check incident
        cursor.execute(
            """
            SELECT
                incident_id,
                incident_type,
                status,
                people_affected,
                severity
            FROM incidents
            WHERE incident_id = %s
            """,
            (incident_id,)
        )

        incident = cursor.fetchone()

        if not incident:
            return jsonify({
                "status": "error",
                "message": "Incident not found"
            }), 404

        if incident["status"] != "Pending":
            return jsonify({
                "status": "error",
                "message": "Incident is not pending"
            }), 409

        # Check resource
        cursor.execute(
            """
            SELECT
                resource_id,
                resource_name,
                resource_type,
                capacity,
                status
            FROM resources
            WHERE resource_id = %s
            """,
            (resource_id,)
        )

        resource = cursor.fetchone()

        if not resource:
            return jsonify({
                "status": "error",
                "message": "Resource not found"
            }), 404

        if resource["status"] != "Available":
            return jsonify({
                "status": "error",
                "message": "Resource is no longer available"
            }), 409

        # Capacity check
        if resource["capacity"] < incident["people_affected"]:
            return jsonify({
                "status": "error",
                "message":
                    "Resource capacity is insufficient"
            }), 400

        # Required resource type
        required_resource = {
            "Flood": "Rescue Boat",
            "Fire": "Fire Engine",
            "Accident": "Ambulance"
        }

        required_type = required_resource.get(
            incident["incident_type"]
        )

        if resource["resource_type"] != required_type:
            return jsonify({
                "status": "error",
                "message": "Resource type is not suitable"
            }), 400

        # Create allocation
        cursor.execute(
            """
            INSERT INTO allocations
            (
                incident_id,
                resource_id,
                assigned_by,
                status
            )
            VALUES
            (
                %s,
                %s,
                %s,
                'Assigned'
            )
            """,
            (
                incident_id,
                resource_id,
                officer_id
            )
        )

        allocation_id = cursor.lastrowid

        # Update incident
        cursor.execute(
            """
            UPDATE incidents
            SET status = 'Assigned'
            WHERE incident_id = %s
            AND status = 'Pending'
            """,
            (incident_id,)
        )

        if cursor.rowcount != 1:
            raise Exception("Incident update failed")

        # Update resource
        cursor.execute(
            """
            UPDATE resources
            SET status = 'Assigned'
            WHERE resource_id = %s
            AND status = 'Available'
            """,
            (resource_id,)
        )

        if cursor.rowcount != 1:
            raise Exception("Resource update failed")

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "Resource allocated successfully",
            "allocation_id": allocation_id,
            "incident_id": incident_id,
            "resource_id": resource_id,
            "resource_name": resource["resource_name"],
            "assigned_by": officer_id,
            "officer_name": officer["name"]
        }), 201

    except ValueError:

        if connection:
            connection.rollback()

        return jsonify({
            "status": "error",
            "message": "IDs must contain valid numbers"
        }), 400

    except Exception as error:

        if connection:
            connection.rollback()

        print("ALLOCATE RESOURCE ERROR:", error)

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# =========================================================
# DASHBOARD STATISTICS
# =========================================================
#
# ADMIN:
#     All incidents.
#
# CITIZEN:
#     Their reported incidents.
#
# OFFICER:
#     Incidents reported by them OR assigned to them.
#
# =========================================================

@app.route(
    "/api/dashboard",
    methods=["GET"]
)
@login_required
def dashboard_statistics():

    connection = None
    cursor = None

    try:

        connection = get_connection()

        cursor = connection.cursor(dictionary=True)

        role = session.get("role")
        user_id = session.get("user_id")

        # -------------------------------------------------
        # INCIDENT COUNTS
        # -------------------------------------------------

        if role == "Admin":

            cursor.execute(
                """
                SELECT COUNT(*) AS total
                FROM incidents
                """
            )

            total_incidents = cursor.fetchone()["total"]

            cursor.execute(
                """
                SELECT COUNT(*) AS total
                FROM incidents
                WHERE status = 'Pending'
                """
            )

            pending_incidents = cursor.fetchone()["total"]

            cursor.execute(
                """
                SELECT COUNT(*) AS total
                FROM incidents
                WHERE status = 'Assigned'
                """
            )

            assigned_incidents = cursor.fetchone()["total"]

        elif role == "Officer":

            # Total incidents visible to this Officer
            cursor.execute(
                """
                SELECT COUNT(*) AS total
                FROM incidents i
                WHERE
                    i.reported_by = %s
                    OR EXISTS (
                        SELECT 1
                        FROM allocations a
                        WHERE a.incident_id = i.incident_id
                        AND a.assigned_by = %s
                        AND a.status = 'Assigned'
                    )
                """,
                (user_id, user_id)
            )

            total_incidents = cursor.fetchone()["total"]

            # Pending incidents visible to this Officer
            cursor.execute(
                """
                SELECT COUNT(*) AS total
                FROM incidents i
                WHERE
                    i.status = 'Pending'
                    AND (
                        i.reported_by = %s
                        OR EXISTS (
                            SELECT 1
                            FROM allocations a
                            WHERE a.incident_id = i.incident_id
                            AND a.assigned_by = %s
                            AND a.status = 'Assigned'
                        )
                    )
                """,
                (user_id, user_id)
            )

            pending_incidents = cursor.fetchone()["total"]

            # Assigned incidents visible to this Officer
            cursor.execute(
                """
                SELECT COUNT(*) AS total
                FROM incidents i
                WHERE
                    i.status = 'Assigned'
                    AND (
                        i.reported_by = %s
                        OR EXISTS (
                            SELECT 1
                            FROM allocations a
                            WHERE a.incident_id = i.incident_id
                            AND a.assigned_by = %s
                            AND a.status = 'Assigned'
                        )
                    )
                """,
                (user_id, user_id)
            )

            assigned_incidents = cursor.fetchone()["total"]

        else:

            # Citizen
            cursor.execute(
                """
                SELECT COUNT(*) AS total
                FROM incidents
                WHERE reported_by = %s
                """,
                (user_id,)
            )

            total_incidents = cursor.fetchone()["total"]

            cursor.execute(
                """
                SELECT COUNT(*) AS total
                FROM incidents
                WHERE reported_by = %s
                AND status = 'Pending'
                """,
                (user_id,)
            )

            pending_incidents = cursor.fetchone()["total"]

            cursor.execute(
                """
                SELECT COUNT(*) AS total
                FROM incidents
                WHERE reported_by = %s
                AND status = 'Assigned'
                """,
                (user_id,)
            )

            assigned_incidents = cursor.fetchone()["total"]

        # -------------------------------------------------
        # AVAILABLE RESOURCES
        # -------------------------------------------------

        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM resources
            WHERE status = 'Available'
            """
        )

        available_resources = cursor.fetchone()["total"]

        # -------------------------------------------------
        # ASSIGNED RESOURCES
        # -------------------------------------------------

        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM resources
            WHERE status = 'Assigned'
            """
        )

        assigned_resources = cursor.fetchone()["total"]

        return jsonify({
            "status": "success",
            "total_incidents": total_incidents,
            "pending_incidents": pending_incidents,
            "assigned_incidents": assigned_incidents,
            "available_resources": available_resources,
            "assigned_resources": assigned_resources,
            "role": role,
            "user_id": user_id
        })

    except Exception as error:

        print("DASHBOARD STATISTICS ERROR:", error)

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# =========================================================
# ADMIN - GET ALL USERS
# =========================================================

@app.route(
    "/api/users",
    methods=["GET"]
)
@admin_required
def get_users():

    connection = None
    cursor = None

    try:

        connection = get_connection()

        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                user_id,
                name,
                email,
                role,
                status,
                created_at
            FROM users
            ORDER BY user_id
            """
        )

        users = cursor.fetchall()

        return jsonify({
            "status": "success",
            "users": users
        })

    except Exception as error:

        print("GET USERS ERROR:", error)

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# =========================================================
# ADMIN - UPDATE USER STATUS
# =========================================================

@app.route(
    "/api/users/<int:user_id>/status",
    methods=["PUT"]
)
@admin_required
def update_user_status(user_id):

    connection = None
    cursor = None

    try:

        data = request.get_json()

        if not data or "status" not in data:
            return jsonify({
                "status": "error",
                "message": "Status is required"
            }), 400

        new_status = str(
            data["status"]
        ).strip()

        if new_status not in [
            "Active",
            "Inactive"
        ]:
            return jsonify({
                "status": "error",
                "message": "Invalid user status"
            }), 400

        if user_id == session.get("user_id"):
            return jsonify({
                "status": "error",
                "message":
                    "You cannot change your own account status"
            }), 400

        connection = get_connection()

        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                user_id,
                name,
                email,
                role,
                status
            FROM users
            WHERE user_id = %s
            """,
            (user_id,)
        )

        user = cursor.fetchone()

        if not user:
            return jsonify({
                "status": "error",
                "message": "User not found"
            }), 404

        old_status = user["status"]

        cursor.execute(
            """
            UPDATE users
            SET status = %s
            WHERE user_id = %s
            """,
            (
                new_status,
                user_id
            )
        )

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "User status updated successfully",
            "user_id": user_id,
            "name": user["name"],
            "old_status": old_status,
            "new_status": new_status
        })

    except Exception as error:

        if connection:
            connection.rollback()

        print("UPDATE USER STATUS ERROR:", error)

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# =========================================================
# ADMIN - UPDATE USER ROLE
# =========================================================

@app.route(
    "/api/users/<int:user_id>/role",
    methods=["PUT"]
)
@admin_required
def update_user_role(user_id):

    connection = None
    cursor = None

    try:

        data = request.get_json()

        if not data or "role" not in data:
            return jsonify({
                "status": "error",
                "message": "Role is required"
            }), 400

        new_role = str(
            data["role"]
        ).strip()

        if new_role not in [
            "Citizen",
            "Officer",
            "Admin"
        ]:
            return jsonify({
                "status": "error",
                "message": "Invalid role"
            }), 400

        if user_id == session.get("user_id"):
            return jsonify({
                "status": "error",
                "message":
                    "You cannot change your own role"
            }), 400

        connection = get_connection()

        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                user_id,
                name,
                email,
                role,
                status
            FROM users
            WHERE user_id = %s
            """,
            (user_id,)
        )

        user = cursor.fetchone()

        if not user:
            return jsonify({
                "status": "error",
                "message": "User not found"
            }), 404

        old_role = user["role"]

        cursor.execute(
            """
            UPDATE users
            SET role = %s
            WHERE user_id = %s
            """,
            (
                new_role,
                user_id
            )
        )

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "User role updated successfully",
            "user_id": user_id,
            "name": user["name"],
            "old_role": old_role,
            "new_role": new_role
        })

    except Exception as error:

        if connection:
            connection.rollback()

        print("UPDATE USER ROLE ERROR:", error)

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# =========================================================
# ADMIN - GET ALL ALLOCATIONS
# =========================================================

@app.route(
    "/api/allocations",
    methods=["GET"]
)
@admin_required
def get_allocations():

    connection = None
    cursor = None

    try:

        connection = get_connection()

        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT

                a.allocation_id,

                a.incident_id,

                a.resource_id,

                a.assigned_by,

                a.assigned_at,

                a.status,

                i.incident_type,

                i.location AS incident_location,

                i.people_affected,

                i.severity,

                r.resource_name,

                r.resource_type,

                r.location AS resource_location,

                r.capacity,

                u.name AS officer_name,

                u.email AS officer_email

            FROM allocations a

            LEFT JOIN incidents i
                ON a.incident_id = i.incident_id

            LEFT JOIN resources r
                ON a.resource_id = r.resource_id

            LEFT JOIN users u
                ON a.assigned_by = u.user_id

            ORDER BY
                a.allocation_id DESC
            """
        )

        allocations = cursor.fetchall()

        return jsonify({
            "status": "success",
            "allocations": allocations
        })

    except Exception as error:

        print("GET ALLOCATIONS ERROR:", error)

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

# =====================================================
# SHELTER MANAGEMENT API
# =====================================================

@app.route("/api/shelters", methods=["GET"])
@admin_required
def get_shelters():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                shelter_id,
                shelter_name,
                location,
                capacity,
                occupied_count,
                (capacity - occupied_count) AS available_spaces,
                contact_number,
                status
            FROM shelters
            ORDER BY shelter_id ASC
        """)

        shelters = cursor.fetchall()

        return jsonify({
            "status": "success",
            "shelters": shelters
        })

    except Exception as error:

        print("GET SHELTERS ERROR:", error)

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


# =====================================================
# SHELTER ASSIGNMENT API
# =====================================================

@app.route("/api/assign-shelter", methods=["POST"])
@admin_required
def assign_shelter():

    connection = None
    cursor = None

    try:
        data = request.get_json()

        incident_id = int(data.get("incident_id", 0))
        shelter_id = int(data.get("shelter_id", 0))
        assigned_people = int(data.get("assigned_people", 0))

        if incident_id <= 0 or shelter_id <= 0 or assigned_people <= 0:
            return jsonify({
                "status": "error",
                "message": "Enter valid incident, shelter and people count"
            }), 400

        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        connection.start_transaction()

        # Check incident
        cursor.execute("""
            SELECT incident_id, people_affected
            FROM incidents
            WHERE incident_id = %s
            FOR UPDATE
        """, (incident_id,))

        incident = cursor.fetchone()

        if not incident:
            connection.rollback()
            return jsonify({
                "status": "error",
                "message": "Incident not found"
            }), 404

        # Check shelter
        cursor.execute("""
            SELECT shelter_id, shelter_name, capacity,
                   occupied_count, status
            FROM shelters
            WHERE shelter_id = %s
            FOR UPDATE
        """, (shelter_id,))

        shelter = cursor.fetchone()

        if not shelter:
            connection.rollback()
            return jsonify({
                "status": "error",
                "message": "Shelter not found"
            }), 404

        if shelter["status"] != "Open":
            connection.rollback()
            return jsonify({
                "status": "error",
                "message": "Shelter is not open"
            }), 409

        available_spaces = (
            shelter["capacity"] - shelter["occupied_count"]
        )

        if assigned_people > available_spaces:
            connection.rollback()
            return jsonify({
                "status": "error",
                "message": "Not enough available spaces"
            }), 409

        # Check people already assigned for this incident
        cursor.execute("""
            SELECT COALESCE(SUM(assigned_people), 0) AS total
            FROM incident_shelters
            WHERE incident_id = %s
        """, (incident_id,))

        already_assigned = cursor.fetchone()["total"]
        total_people = incident["people_affected"] or 0

        if already_assigned + assigned_people > total_people:
            connection.rollback()
            return jsonify({
                "status": "error",
                "message": "Assigned people exceed incident population"
            }), 409

        # Prevent duplicate assignment to the same shelter
        cursor.execute("""
            SELECT incident_shelter_id
            FROM incident_shelters
            WHERE incident_id = %s AND shelter_id = %s
        """, (incident_id, shelter_id))

        if cursor.fetchone():
            connection.rollback()
            return jsonify({
                "status": "error",
                "message": "This incident is already assigned to this shelter"
            }), 409

        # Insert assignment
        cursor.execute("""
            INSERT INTO incident_shelters
            (incident_id, shelter_id, assigned_people)
            VALUES (%s, %s, %s)
        """, (incident_id, shelter_id, assigned_people))

        # Update shelter occupancy and status
        cursor.execute("""
            UPDATE shelters
            SET occupied_count = occupied_count + %s,
                status = CASE
                    WHEN occupied_count + %s >= capacity THEN 'Full'
                    ELSE 'Open'
                END
            WHERE shelter_id = %s
        """, (assigned_people, assigned_people, shelter_id))

        connection.commit()

        return jsonify({
            "status": "success",
            "message": "People assigned to shelter successfully",
            "shelter_name": shelter["shelter_name"],
            "assigned_people": assigned_people,
            "available_spaces": available_spaces - assigned_people
        }), 200

    except Exception as error:

        if connection:
            connection.rollback()

        print("SHELTER ASSIGNMENT ERROR:", error)

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()

# =========================================================
# START SERVER
# =========================================================

if __name__ == "__main__":

    app.run(
        debug=True
    )