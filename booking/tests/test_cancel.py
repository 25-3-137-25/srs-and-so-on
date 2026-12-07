from datetime import datetime, timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from booking.models import Equipment, Reservation


class CancelReservationTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user("user1", password="pass-12345")
        self.other = User.objects.create_user("user2", password="pass-12345")
        self.eq = Equipment.objects.create(
            name="Микроскоп", inventory_number="MS-001"
        )
        start = timezone.make_aware(datetime(2026, 11, 15, 10, 0))
        self.reservation = Reservation.objects.create(
            equipment=self.eq, user=self.user,
            start=start, end=start + timedelta(hours=2),
            purpose="Лабораторная", confirmed=True, is_cancelled=False
        )

    def test_user_can_cancel_own_reservation(self):
        self.client.force_login(self.user)
        url = reverse("reservation_cancel", args=[self.reservation.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.reservation.refresh_from_db()
        self.assertTrue(self.reservation.is_cancelled)

    def test_cancelled_slot_becomes_available(self):
        self.reservation.is_cancelled = True
        self.reservation.save()
        new_reservation = Reservation(
            equipment=self.eq, user=self.user,
            start=self.reservation.start, end=self.reservation.end,
            purpose="Новая бронь", confirmed=True
        )
        new_reservation.full_clean()
        new_reservation.save()
        self.assertEqual(Reservation.objects.filter(equipment=self.eq).count(), 2)

    def test_other_user_cannot_cancel(self):
        self.client.force_login(self.other)
        url = reverse("reservation_cancel", args=[self.reservation.pk])
        response = self.client.post(url)
        self.assertEqual(response.status_code, 404)