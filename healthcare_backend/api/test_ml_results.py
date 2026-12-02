from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import User


class MlResultsApiTests(APITestCase):
    def login_as(self, role):
        user = User.objects.create_user(username=f"{role}@example.com", password="secret-pass-123", role=role)
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def test_requires_login(self):
        response = self.client.get("/api/ml-results/")
        self.assertIn(response.status_code, (401, 403))

    def test_patients_are_blocked(self):
        self.login_as("patient")
        response = self.client.get("/api/ml-results/")
        self.assertEqual(response.status_code, 403)

    def test_doctor_gets_all_result_sections(self):
        self.login_as("doctor")
        response = self.client.get("/api/ml-results/")
        self.assertEqual(response.status_code, 200)
        for key in ("overall", "bootstrap", "gender", "age", "feature_importance", "calibration", "models"):
            self.assertIn(key, response.data)
        roc_auc = next(row for row in response.data["overall"] if row["Metric"] == "ROC-AUC")
        self.assertIsInstance(roc_auc["Original model (with age)"], float)
        self.assertIsInstance(response.data["models"]["with_age"]["threshold"], float)
