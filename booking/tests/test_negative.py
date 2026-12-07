from datetime import datetime, timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.core.exceptions import ValidationError
from booking.models import Equipment, Reservation


class NegativeValidationTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user("user1", password="pass-12345")
        self.eq = Equipment.objects.create(
            name="Микроскоп", inventory_number="MS-001"
        )
        self.start = timezone.make_aware(datetime(2026, 11, 25, 10, 0))
        self.end = self.start + timedelta(hours=2)

    def test_invalid_interval_end_before_start(self):
        reservation = Reservation(
            equipment=self.eq, user=self.user,
            start=self.end, end=self.start,
            purpose="Некорректный интервал", confirmed=True
        )
        with self.assertRaises(ValidationError):
            reservation.full_clean()

    def test_overlapping_reservation_via_form(self):
        Reservation.objects.create(
            equipment=self.eq, user=self.user,
            start=self.start, end=self.end,
            purpose="Первая бронь", confirmed=True
        )
        self.client.force_login(self.user)
        response = self.client.post(reverse("reservation_create"), {
            "equipment": self.eq.pk,
            "start": (self.start + timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M"),
            "end": (self.end + timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M"),
            "purpose": "Пересекающаяся бронь"
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Reservation.objects.count(), 1)

    def test_delete_via_get_not_allowed(self):
        reservation = Reservation.objects.create(
            equipment=self.eq, user=self.user,
            start=self.start, end=self.end,
            purpose="Бронь для удаления", confirmed=True
        )
        self.client.force_login(self.user)
        url = reverse("reservation_delete", args=[reservation.pk])
        response = self.client.get(url)
        self.assertIn(response.status_code, [403, 405])
        self.assertTrue(Reservation.objects.filter(pk=reservation.pk).exists())