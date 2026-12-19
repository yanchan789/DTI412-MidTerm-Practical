from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Category, Event, User


class EventQueryTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("organizer@example.com", "password123")
        self.web = Category.objects.create(name="Web Development", slug="web-dev")
        self.data = Category.objects.create(name="Data", slug="data")
        self.cheap = Event.objects.create(
            title="Cheap data event", description="Test", category=self.data,
            organizer=self.user, starts_at=timezone.now(), location="Online",
            price=Decimal("49.99"), max_capacity=1,
        )
        self.web_event = Event.objects.create(
            title="Web event", description="Test", category=self.web,
            organizer=self.user, starts_at=timezone.now(), location="Online",
            price=Decimal("100.00"), max_capacity=1,
        )
        self.inactive = Event.objects.create(
            title="Inactive", description="Test", category=self.data,
            organizer=self.user, starts_at=timezone.now(), location="Online",
            price=Decimal("10.00"), max_capacity=1, is_active=False,
        )

    def test_active_events_eager_load_relations_in_two_queries(self):
        with self.assertNumQueries(2):
            events = list(Event.objects.active_with_details())
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0].category.name, "Data")
        self.assertEqual(events[0].organizer.email, "organizer@example.com")

    def test_q_lookup_matches_low_price_or_web_category(self):
        self.assertCountEqual(
            Event.objects.under_fifty_or_web_dev(),
            [self.cheap, self.web_event, self.inactive],
        )

    def test_f_lookup_finds_events_over_capacity(self):
        self.cheap.attendees.add(
            User.objects.create_user("attendee@example.com", "password123")
        )
        self.cheap.attendees.add(
            User.objects.create_user("second-attendee@example.com", "password123")
        )
        self.assertEqual(list(Event.objects.over_capacity()), [self.cheap])


class EventApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("organizer@example.com", "password123")
        self.category = Category.objects.create(name="Web Development", slug="web-dev")
        self.event = Event.objects.create(
            title="Django Conference", description="Django talks",
            category=self.category, organizer=self.user,
            starts_at=timezone.now() + timedelta(days=30), location="Online",
            price=Decimal("25.00"), max_capacity=100,
        )

    def test_registration_and_email_token_authentication(self):
        response = self.client.post(
            "/api/auth/register/",
            {"email": "new@example.com", "password": "securepass123"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        response = self.client.post(
            "/api/auth/token/",
            {"email": "new@example.com", "password": "securepass123"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("token", response.data)

    def test_registration_page_renders_and_creates_account(self):
        response = self.client.get("/auth/register/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Create an Account or Register")
        self.assertContains(response, 'name="first_name"')

        response = self.client.post(
            "/auth/register/",
            {
                "first_name": "Root",
                "last_name": "User",
                "email": "root@example.com",
                "password": "securepass123",
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Your account has been created.")
        self.assertTrue(User.objects.filter(email="root@example.com").exists())

    def test_registration_page_displays_password_validation_errors(self):
        response = self.client.post(
            "/auth/register/",
            {"email": "short@example.com", "password": "short"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "at least 8 characters")
        self.assertFalse(User.objects.filter(email="short@example.com").exists())

    def test_public_dashboard_and_login_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Meet the people shaping what comes next.")

        response = self.client.get("/auth/login/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Log in")

    def test_public_login_creates_session(self):
        response = self.client.post(
            "/auth/login/",
            {"email": "organizer@example.com", "password": "password123"},
        )
        self.assertRedirects(response, "/")
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_event_crud_and_invalid_input_status_codes(self):
        response = self.client.get("/api/events/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

        self.client.force_authenticate(self.user)
        payload = {
            "title": "New conference", "description": "More talks",
            "category": self.category.id,
            "starts_at": (timezone.now() + timedelta(days=60)).isoformat(),
            "location": "Online", "price": "0.00", "max_capacity": 50,
        }
        response = self.client.post("/api/events/", payload, format="json")
        self.assertEqual(response.status_code, 201)
        event_id = response.data["id"]

        response = self.client.patch(
            f"/api/events/{event_id}/", {"title": "Updated conference"}, format="json"
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.post("/api/events/", {"title": ""}, format="json")
        self.assertEqual(response.status_code, 400)

        response = self.client.delete(f"/api/events/{event_id}/")
        self.assertEqual(response.status_code, 204)
        response = self.client.get(f"/api/events/{event_id}/")
        self.assertEqual(response.status_code, 404)

    def test_filters_and_event_registration(self):
        response = self.client.get("/api/events/?deal=true&category=web-dev")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

        self.client.force_authenticate(self.user)
        response = self.client.post(f"/api/events/{self.event.id}/registration/")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            self.client.post(f"/api/events/{self.event.id}/registration/").status_code,
            400,
        )
        self.assertEqual(
            self.client.delete(f"/api/events/{self.event.id}/registration/").status_code,
            204,
        )
