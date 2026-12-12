import os
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command, CommandError
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import ChatHistory


@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage",
        },
    }
)
class CampusGuideTests(TestCase):
    def test_landing_page_is_public_and_uses_college_information(self):
        response = self.client.get(reverse("landing"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "DVR &amp; Dr. HS MIC College of Technology")
        self.assertContains(response, "office@mictech.ac.in")
        self.assertContains(response, "exams.mictech.ac.in")
        self.assertContains(response, "/static/img/mic-campus.png")

    def test_chat_answers_exam_question_for_anonymous_visitors_without_saving_history(self):
        response = self.client.post(
            reverse("get_response"),
            {"message": "Where can I find the exam timetable?"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("examinations portal", response.json()["reply"])
        self.assertEqual(response.json()["links"][0]["url"], "https://exams.mictech.ac.in/Login.aspx")
        self.assertEqual(ChatHistory.objects.count(), 0)

    def test_chat_saves_history_only_for_authenticated_users(self):
        user = User.objects.create_user(username="student", password="test-password")
        self.client.force_login(user)

        response = self.client.post(
            reverse("get_response"),
            {"message": "Where is MIC College located?"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("Kanchikacherla", response.json()["reply"])
        self.assertEqual(ChatHistory.objects.get().user, user)

    def test_chat_rejects_empty_or_oversized_questions(self):
        empty_response = self.client.post(reverse("get_response"), {"message": "  "})
        long_response = self.client.post(reverse("get_response"), {"message": "x" * 501})

        self.assertEqual(empty_response.status_code, 400)
        self.assertEqual(long_response.status_code, 400)

    def test_chat_endpoint_only_accepts_post_requests(self):
        response = self.client.get(reverse("get_response"), {"message": "hello"})

        self.assertEqual(response.status_code, 405)

    def test_admin_login_does_not_create_default_admin_account(self):
        response = self.client.post(
            reverse("admin_login"),
            {"username": "admin", "password": "admin"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="admin").exists())

    def test_admin_bootstrap_skips_when_environment_is_unset(self):
        with patch.dict(os.environ, {
            "MIC_ADMIN_USERNAME": "",
            "MIC_ADMIN_EMAIL": "",
            "MIC_ADMIN_PASSWORD": "",
        }):
            call_command("bootstrap_admin", verbosity=0)

        self.assertEqual(User.objects.count(), 0)

    def test_admin_bootstrap_requires_a_username_and_password(self):
        with patch.dict(os.environ, {
            "MIC_ADMIN_USERNAME": "mic-staff",
            "MIC_ADMIN_EMAIL": "",
            "MIC_ADMIN_PASSWORD": "",
        }):
            with self.assertRaises(CommandError):
                call_command("bootstrap_admin", verbosity=0)

        self.assertEqual(User.objects.count(), 0)

    def test_admin_bootstrap_creates_a_staff_superuser_from_environment(self):
        credentials = {
            "MIC_ADMIN_USERNAME": "mic-staff",
            "MIC_ADMIN_EMAIL": "staff@example.edu",
            "MIC_ADMIN_PASSWORD": "A-strong-uncommon-password-2026",
        }
        with patch.dict(os.environ, credentials):
            call_command("bootstrap_admin", verbosity=0)

        user = User.objects.get(username="mic-staff")
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.check_password(credentials["MIC_ADMIN_PASSWORD"]))
        response = self.client.post(
            reverse("admin_login"),
            {
                "username": credentials["MIC_ADMIN_USERNAME"],
                "password": credentials["MIC_ADMIN_PASSWORD"],
            },
        )
        self.assertRedirects(
            response,
            reverse("admin_dashboard"),
            fetch_redirect_response=False,
        )

    def test_admin_bootstrap_does_not_promote_a_student_account(self):
        student = User.objects.create_user(username="existing-student")
        credentials = {
            "MIC_ADMIN_USERNAME": student.username,
            "MIC_ADMIN_PASSWORD": "A-strong-uncommon-password-2026",
        }

        with patch.dict(os.environ, credentials):
            with self.assertRaises(CommandError):
                call_command("bootstrap_admin", verbosity=0)

        student.refresh_from_db()
        self.assertFalse(student.is_staff)

    def test_account_pages_share_accessible_role_tabs(self):
        for route, current_tab in (
            ("login", "student-login"),
            ("registration", "student-register"),
            ("admin_login", "staff-login"),
        ):
            with self.subTest(route=route):
                response = self.client.get(reverse(route))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'aria-label="Account navigation"')
                self.assertContains(response, f'data-current-tab="{current_tab}"')
                self.assertNotContains(response, "autofocus")

    def test_student_login_remember_option_extends_session_and_honors_safe_next(self):
        user = User.objects.create_user(username="student", password="test-password")

        response = self.client.post(
            reverse("login") + "?next=/student-area/",
            {"username": "student", "password": "test-password", "remember_me": "on"},
        )

        self.assertRedirects(response, "/student-area/", fetch_redirect_response=False)
        self.assertGreater(self.client.session.get_expiry_age(), 13 * 24 * 60 * 60)

    def test_student_login_rejects_external_next_url(self):
        User.objects.create_user(username="student", password="test-password")

        response = self.client.post(
            reverse("login"),
            {
                "username": "student",
                "password": "test-password",
                "next": "https://example.com/",
            },
        )

        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)
