import json

from django.test import Client, TestCase

from accounts.models import User

from .models import SlfProfile
from .views import today_ph

VALID = {
    "name_of_operator": "Metro Cebu SLF Development Corp.",
    "client_type": "Private",
    "address_province": "Cebu",
    "address_municipality_city": "Cebu City",
    "address_brgy": "Binaliw",
    "address_street": "Landfill Rd",
    "date_established": "2015-06-01",
    "email_add": "Operator@SLF.ph",
    "contact": "09171234567",
    "geotag": "10.3157, 123.8854",
    "ceo_owner_pres": "Juan Dela Cruz",
    "name_of_pco_representative": "Maria Santos",
}


class OperatorProfileApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("staff@denr.gov.ph", "Passw0rd!", is_verified=True)
        self.client.force_login(self.user)

    def post(self, payload):
        return self.client.post("/api/operator-profile", json.dumps(payload), content_type="application/json")

    def test_next_id_starts_at_1(self):
        self.assertEqual(self.client.get("/api/operator-profile/next-id").json(), {"operator_id": 1})

    def test_create_and_increment(self):
        r = self.post(VALID)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["operator_id"], 1)
        row = SlfProfile.objects.get()
        self.assertEqual(row.operator_id, f"SLF-{today_ph().year}-001")
        self.assertEqual(row.email_address, "operator@slf.ph")
        self.assertEqual(row.address, "Landfill Rd, Binaliw, Cebu City, Cebu")
        self.assertEqual(str(row.latitude), "10.3157000")
        self.assertEqual(row.created_by, self.user)
        self.assertEqual(self.client.get("/api/operator-profile/next-id").json()["operator_id"], 2)

    def test_duplicate_email_is_409(self):
        self.post(VALID)
        r = self.post({**VALID, "email_add": "OPERATOR@slf.ph"})
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["detail"]["code"], "EMAIL_EXISTS")

    def test_validation_errors(self):
        r = self.post({**VALID, "geotag": "99, 200", "client_type": "x", "address_street": None})
        self.assertEqual(r.status_code, 400)
        errs = r.json()["detail"]["errors"]
        self.assertIn("geotag", errs)
        self.assertIn("client_type", errs)

    def test_street_optional_and_bad_json(self):
        self.assertEqual(self.post({**VALID, "address_street": None}).status_code, 201)
        r = self.client.post("/api/operator-profile", "nope", content_type="application/json")
        self.assertEqual(r.status_code, 400)


class AuthTests(TestCase):
    def setUp(self):
        self.verified = User.objects.create_user("ok@denr.gov.ph", "Passw0rd!", is_verified=True)
        self.unverified = User.objects.create_user("new@denr.gov.ph", "Passw0rd!")

    def test_anonymous_gets_401(self):
        for method, url in (("get", "/api/operator-profile/next-id"), ("get", "/api/auth/me"),
                            ("post", "/api/operator-profile")):
            r = getattr(self.client, method)(url)
            self.assertEqual(r.status_code, 401, url)
            self.assertEqual(r.json()["detail"]["code"], "AUTH_REQUIRED")

    def test_unverified_user_blocked_even_with_session(self):
        self.client.force_login(self.unverified)
        self.assertEqual(self.client.get("/api/operator-profile/next-id").status_code, 401)

    def test_login_success_redirects_to_form_and_unlocks_api(self):
        r = self.client.post("/login/", {"email": "OK@denr.gov.ph", "password": "Passw0rd!"})
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r["Location"].endswith("/slf-profile"))
        self.assertEqual(self.client.get("/api/auth/me").json(), {"email": "ok@denr.gov.ph"})
        
    def test_login_page_always_shows_even_when_logged_in(self):
        self.client.force_login(self.verified)
        r = self.client.get("/login/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "currently logged in as")
        self.assertContains(r, 'name="password"')

    def test_login_switches_account(self):
        self.client.force_login(self.verified)
        other = User.objects.create_user("other@denr.gov.ph", "Passw0rd!", is_verified=True)
        self.client.post("/login/", {"email": other.email, "password": "Passw0rd!"})
        self.assertEqual(self.client.get("/api/auth/me").json(), {"email": "other@denr.gov.ph"})
    def test_login_wrong_password(self):
        r = self.client.post("/login/", {"email": "ok@denr.gov.ph", "password": "nope"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Incorrect email or password.")
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)

    def test_login_unverified_is_refused(self):
        r = self.client.post("/login/", {"email": "new@denr.gov.ph", "password": "Passw0rd!"})
        self.assertContains(r, "verify your email")
        self.assertEqual(self.client.get("/api/auth/me").status_code, 401)

    def test_csrf_is_enforced_and_logout_works(self):
        c = Client(enforce_csrf_checks=True)
        c.force_login(self.verified)
        me = c.get("/api/auth/me")  # sets the csrftoken cookie
        token = me.cookies["csrftoken"].value
        body = json.dumps(VALID)
        no_token = c.post("/api/operator-profile", body, content_type="application/json")
        self.assertEqual(no_token.status_code, 403)
        ok = c.post("/api/operator-profile", body, content_type="application/json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(ok.status_code, 201)
        c.post("/api/auth/logout", content_type="application/json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(c.get("/api/auth/me").status_code, 401)