# 🎓 Campus Management System: Dynamic Rule Engine

This repository contains a full-stack web application designed to manage campus regulations through a dynamic, logic-based rule engine. Built with Python and Flask, it demonstrates core Software Engineering principles including Role-Based Access Control (RBAC), RESTful API design, and ORM-based database management.

## 🌟 Key Features

* **Role-Based Access Control (RBAC):** Secure login system segregating users into `Admin` and `Student` roles with distinct dashboards and privileges.
* **Dynamic Rule Engine:** Administrators can create, edit, and delete campus rules dynamically. Rules are built using logical operators (e.g., GPA > 3.0, Hour < 22, Failed Lessons status) and evaluated securely on the backend.
* **Student Portal:** An interactive UI where students can query active campus rules against their current academic and scheduling status to receive immediate, logic-driven feedback.
* **RESTful API:** Clean separation of concerns with backend API endpoints (`/api/rules`, `/api/login`, `/api/check-rule`) communicating with a Vanilla JavaScript frontend.
* **Persistent Database:** Utilizes `Flask-SQLAlchemy` and `SQLite` for reliable storage of user credentials and complex rule logic.

## 🛠️ Tech Stack
* **Backend:** Python, Flask
* **Database:** SQLite, SQLAlchemy (ORM)
* **Frontend:** HTML5, CSS3, Vanilla JavaScript
* **Environment:** Designed to run seamlessly locally or via Google Colab with proxy porting.

## 🚀 How to Run

1. Clone the repository:
   ```bash
   git clone [https://github.com/your-username/campus-management-system.git](https://github.com/your-username/campus-management-system.git)
