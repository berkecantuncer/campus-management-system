# Campus Management System: Dynamic Rule Engine

A web application for managing campus rules, built with Python, Flask and SQLAlchemy.

## Features

- **Role-based access control:** `admin` users can create, edit and delete rules. `student` users can only view and check them. The role is checked on the server for every request.
- **Rule engine:** rules such as `gpa > 3.0 and hour < 22` are stored in the database and evaluated by a small parser that accepts only known fields and operators.
- **REST API** with a vanilla JavaScript frontend.

## Security review

I reviewed the first version of this project and fixed these problems with the help of an AI assistant:

| Problem | Fix |
|---|---|
| The API did not check who was calling it, so anyone could change rules without logging in | Server-side sessions and a role check on every rule endpoint |
| Passwords were stored as plain text, with `123` as the default | Salted password hashes, no default password in the code |
| Rule conditions were executed with `eval()` | An allow-list parser that never executes the text |
| Rule text was inserted with `innerHTML` (stored XSS) | Text is added with `textContent` |

Known limits: there is no login rate limiting, and the app uses Flask's development server, so it is not ready for production.

## Run

```bash
git clone https://github.com/berkecantuncer/campus-management-system.git
cd campus-management-system
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. The passwords for `admin` and `ogrenci` are printed once on the first run. To choose them yourself, set `ADMIN_PASSWORD` and `STUDENT_PASSWORD` before the first run. Set `SECRET_KEY` to keep users logged in after a restart.

## Test

```bash
python -m unittest -v
```
