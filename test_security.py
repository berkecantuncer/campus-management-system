"""Security tests. Run with: python -m unittest -v"""
import os
import unittest

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["ADMIN_PASSWORD"] = "test-admin-pw"
os.environ["STUDENT_PASSWORD"] = "test-student-pw"

from app import CampusRule, User, app, db  # noqa: E402

RULE = {"name": "Library", "condition": "gpa > 3.0 and hour < 22 and failed_lessons == False",
        "success_msg": "yes", "fail_msg": "no"}


class SecurityTests(unittest.TestCase):
    def setUp(self):
        with app.app_context():
            CampusRule.query.delete()
            db.session.commit()
        self.anonymous = app.test_client()
        self.admin = self.log_in("admin", "test-admin-pw")
        self.student = self.log_in("ogrenci", "test-student-pw")

    def log_in(self, username, password):
        client = app.test_client()
        response = client.post("/api/login", json={"username": username, "password": password})
        self.assertEqual(response.status_code, 200)
        return client

    def add_rule(self):
        self.assertEqual(self.admin.post("/api/rules", json=RULE).status_code, 200)
        return self.admin.get("/api/rules").get_json()[0]["id"]

    def test_anonymous_user_is_rejected(self):
        rule_id = self.add_rule()
        self.assertEqual(self.anonymous.get("/api/rules").status_code, 401)
        self.assertEqual(self.anonymous.post("/api/rules", json=RULE).status_code, 401)
        self.assertEqual(self.anonymous.delete(f"/api/rules/{rule_id}").status_code, 401)
        self.assertEqual(self.anonymous.post("/api/check-rule", json={"rule_id": rule_id}).status_code, 401)

    def test_student_cannot_change_rules(self):
        rule_id = self.add_rule()
        self.assertEqual(self.student.post("/api/rules", json=RULE).status_code, 403)
        self.assertEqual(self.student.post("/api/rules", json={**RULE, "id": rule_id}).status_code, 403)
        self.assertEqual(self.student.delete(f"/api/rules/{rule_id}").status_code, 403)
        self.assertEqual(len(self.admin.get("/api/rules").get_json()), 1)

    def test_admin_can_edit_and_delete(self):
        rule_id = self.add_rule()
        self.assertEqual(self.admin.post("/api/rules", json={**RULE, "id": str(rule_id), "name": "New"}).status_code, 200)
        self.assertEqual(self.admin.get("/api/rules").get_json()[0]["name"], "New")
        self.assertEqual(self.admin.delete(f"/api/rules/{rule_id}").status_code, 200)
        self.assertEqual(self.admin.get("/api/rules").get_json(), [])

    def test_logout_ends_access(self):
        self.admin.post("/api/logout")
        self.assertEqual(self.admin.get("/api/rules").status_code, 401)

    def test_wrong_password_is_rejected(self):
        for name in ("admin", "nobody"):
            response = self.anonymous.post("/api/login", json={"username": name, "password": "123"})
            self.assertEqual(response.status_code, 401)

    def test_passwords_are_hashed(self):
        with app.app_context():
            for user in User.query.all():
                self.assertNotIn("test-", user.password_hash)

    def test_code_in_condition_is_rejected(self):
        for condition in ("().__class__.__base__.__subclasses__().__len__() > 0", "gpa > 3.0 or True",
                          "gpa > 3.0\n", "__import__('os')", "", None):
            response = self.admin.post("/api/rules", json={**RULE, "condition": condition})
            self.assertEqual(response.status_code, 400, condition)

    def test_code_already_in_database_is_not_executed(self):
        with app.app_context():
            rule = CampusRule(**{**RULE, "condition": "().__class__ is not None"})
            db.session.add(rule)
            db.session.commit()
            rule_id = rule.id
        self.assertEqual(self.student.post("/api/check-rule", json={"rule_id": rule_id}).status_code, 400)

    def test_rule_engine_still_works(self):
        rule_id = self.add_rule()
        for gpa, hour, failed, expected in (("3.5", "12", "false", True), ("3.0", "12", "false", False),
                                            ("3.5", "22", "false", False), ("3.5", "12", "true", False)):
            response = self.student.post("/api/check-rule", json={
                "rule_id": str(rule_id), "gpa": gpa, "hour": hour, "failed_lessons": failed})
            self.assertEqual(response.get_json()["result"], expected)

    def test_page_does_not_use_inner_html(self):
        page = self.anonymous.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertNotIn("innerHTML", page.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
