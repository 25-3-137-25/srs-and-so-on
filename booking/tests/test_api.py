from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from datetime import datetime, timedelta
from django.utils import timezone
from booking.models import Equipment
from booking.models import Equipment, Reservation

class ReservationAPITests(TestCase):
    def test_unauthenticated_user_gets_forbidden(self):
        response = self.client.get(reverse("reservation_api"))
        self.assertIn(response.status_code, [401, 403])

    def test_authenticated_user_gets_json_array(self):
        user = get_user_model().objects.create_user(
            "api-user", password="pass-12345"
        )
        self.client.force_login(user)
        response = self.client.get(reverse("reservation_api"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    def test_api_returns_only_own_reservations(self):
        user1 = get_user_model().objects.create_user(
            "api-user1", password="pass-12345"
        )
        user2 = get_user_model().objects.create_user(
            "api-user2", password="pass-12345"
        )
        eq = Equipment.objects.create(
            name="Тестовое оборудование", inventory_number="TE-001"
        )
        start = timezone.make_aware(datetime(2026, 11, 30, 10, 0))
        Reservation.objects.create(
            equipment=eq, user=user1,
            start=start, end=start + timedelta(hours=1),
            purpose="Бронь user1", confirmed=True
        )
        Reservation.objects.create(
            equipment=eq, user=user2,
            start=start + timedelta(hours=2), end=start + timedelta(hours=3),
            purpose="Бронь user2", confirmed=True
        )
        self.client.force_login(user1)
        response = self.client.get(reverse("reservation_api"))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["purpose"], "Бронь user1")
