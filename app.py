"""Campus Management System: role-based access control and a dynamic rule engine."""
import operator
import os
import re
import secrets
from functools import wraps

from flask import Flask, jsonify, render_template, request, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///campus.db")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
db = SQLAlchemy(app)

# Compared against when the username does not exist, so both cases take similar time.
DUMMY_HASH = generate_password_hash(secrets.token_hex(16))


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)


class CampusRule(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    condition = db.Column(db.String(200), nullable=False)
    success_msg = db.Column(db.Text, nullable=False)
    fail_msg = db.Column(db.Text, nullable=False)


# --- Access control -------------------------------------------------------

def require_role(*roles):
    """Allow the request only if the logged-in user has one of the given roles."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user_id = session.get("user_id")
            # The role is read from the database, never from the client.
            user = db.session.get(User, user_id) if user_id else None
            if user is None:
                return jsonify({"error": "Giriş yapmalısınız"}), 401
            if user.role not in roles:
                return jsonify({"error": "Bu işlem için yetkiniz yok"}), 403
            return view(*args, **kwargs)
        return wrapper
    return decorator


# --- Rule engine ----------------------------------------------------------

OPERATORS = {">": operator.gt, "<": operator.lt, "==": operator.eq}
NUMBER_CHECK = re.compile(r"(gpa|hour) (>|<|==) ([0-9]{1,3}(?:\.[0-9]{1,3})?)")
FAILED_CHECK = re.compile(r"failed_lessons == (True|False)")


def parse_condition(text):
    """Turn 'gpa > 3.0 and hour < 22' into a list of checks.

    Only the known fields and operators are accepted. The text is never
    executed as code; anything else raises ValueError.
    """
    if not isinstance(text, str) or len(text) > 200:
        raise ValueError("invalid condition")
    checks = []
    for part in text.split(" and "):
        if match := NUMBER_CHECK.fullmatch(part):
            field, op, value = match.groups()
            checks.append((field, OPERATORS[op], float(value)))
        elif match := FAILED_CHECK.fullmatch(part):
            checks.append(("failed_lessons", operator.eq, match.group(1) == "True"))
        else:
            raise ValueError("invalid condition")
    return checks


def evaluate_condition(text, values):
    return all(op(values[field], expected) for field, op, expected in parse_condition(text))


# --- Routes ---------------------------------------------------------------

def json_object():
    data = request.get_json()
    return data if isinstance(data, dict) else {}


@app.post("/api/login")
def login():
    data = json_object()
    user = User.query.filter_by(username=str(data.get("username", ""))).first()
    password_ok = check_password_hash(
        user.password_hash if user else DUMMY_HASH, str(data.get("password", ""))
    )
    if user is None or not password_ok:
        return jsonify({"status": "error"}), 401
    session.clear()
    session["user_id"] = user.id
    return jsonify({"status": "success", "role": user.role})


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify({"m": "ok"})


@app.get("/api/rules")
@require_role("admin", "student")
def list_rules():
    return jsonify([
        {"id": r.id, "name": r.name, "cond": r.condition, "s_msg": r.success_msg, "f_msg": r.fail_msg}
        for r in CampusRule.query.all()
    ])


@app.post("/api/rules")
@require_role("admin")
def save_rule():
    data = json_object()
    fields = {key: data.get(key) for key in ("name", "condition", "success_msg", "fail_msg")}
    if not all(isinstance(value, str) for value in fields.values()):
        return jsonify({"error": "Eksik veya hatalı alan"}), 400
    if not 1 <= len(fields["name"]) <= 100:
        return jsonify({"error": "Kural başlığı 1-100 karakter olmalı"}), 400
    try:
        parse_condition(fields["condition"])
    except ValueError:
        return jsonify({"error": "Geçersiz kural koşulu"}), 400

    if data.get("id"):
        try:
            rule = db.session.get(CampusRule, int(data["id"]))
        except (TypeError, ValueError):
            rule = None
        if rule is None:
            return jsonify({"error": "Kural bulunamadı"}), 404
        for key, value in fields.items():
            setattr(rule, key, value)
    else:
        db.session.add(CampusRule(**fields))
    db.session.commit()
    return jsonify({"m": "ok"})


@app.delete("/api/rules/<int:rule_id>")
@require_role("admin")
def delete_rule(rule_id):
    CampusRule.query.filter_by(id=rule_id).delete()
    db.session.commit()
    return jsonify({"m": "ok"})


@app.post("/api/check-rule")
@require_role("admin", "student")
def check_rule():
    data = json_object()
    try:
        rule = db.session.get(CampusRule, int(data.get("rule_id")))
        values = {
            "gpa": float(data.get("gpa", 0)),
            "hour": int(data.get("hour", 0)),
            "failed_lessons": data.get("failed_lessons") == "true",
        }
        if rule is None:
            return jsonify({"error": "Kural bulunamadı"}), 404
        result = evaluate_condition(rule.condition, values)
    except (TypeError, ValueError, OverflowError):
        return jsonify({"error": "Sorgu Hatası"}), 400
    return jsonify({"result": result, "message": rule.success_msg if result else rule.fail_msg})


@app.get("/")
def index():
    return render_template("index.html")


# --- Setup ----------------------------------------------------------------

def create_default_users():
    """Create the first admin and student. No password is written in the code."""
    for username, role, variable in (
        ("admin", "admin", "ADMIN_PASSWORD"),
        ("ogrenci", "student", "STUDENT_PASSWORD"),
    ):
        if User.query.filter_by(username=username).first():
            continue
        password = os.environ.get(variable)
        if not password:
            password = secrets.token_urlsafe(12)
            print(f"[setup] '{username}' password (shown only once): {password}")
        db.session.add(User(username=username, password_hash=generate_password_hash(password), role=role))
    db.session.commit()


with app.app_context():
    db.create_all()
    create_default_users()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
