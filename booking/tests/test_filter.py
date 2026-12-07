from datetime import datetime, timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from booking.models import Equipment, Reservation


class FilterReservationTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user1 = User.objects.create_user("user1", password="pass-12345")
        self.user2 = User.objects.create_user("user2", password="pass-12345")

        self.eq1 = Equipment.objects.create(
            name="Микроскоп", inventory_number="MS-001"
        )
        self.eq2 = Equipment.objects.create(
            name="Осциллограф", inventory_number="OS-001"
        )

        start = timezone.make_aware(datetime(2026, 11, 20, 10, 0))

        # Бронь user1 на eq1
        self.res1 = Reservation.objects.create(
            equipment=self.eq1, user=self.user1,
            start=start, end=start + timedelta(hours=1),
            purpose="Бронь 1", confirmed=True
        )
        # Бронь user1 на eq2
        self.res2 = Reservation.objects.create(
            equipment=self.eq2, user=self.user1,
            start=start + timedelta(hours=2), end=start + timedelta(hours=3),
            purpose="Бронь 2", confirmed=True
        )
        # Чужая бронь user2 на eq1
        self.res3 = Reservation.objects.create(
            equipment=self.eq1, user=self.user2,
            start=start, end=start + timedelta(hours=1),
            purpose="Чужая бронь", confirmed=True
        )

    def test_filter_by_equipment(self):
        """Проверка фильтрации по оборудованию"""
        self.client.force_login(self.user1)
        response = self.client.get(f"/booking/?equipment_id={self.eq1.pk}")

        self.assertEqual(response.status_code, 200)
        # Проверяем, что нужное оборудование есть
        self.assertContains(response, "Микроскоп")
        # Проверяем, что другое оборудование отсутствует
        self.assertNotContains(response, "Осциллограф")

    def test_filter_does_not_expose_other_user_data(self):
        """Проверка изоляции данных: чужие брони не видны"""
        self.client.force_login(self.user1)
        response = self.client.get("/booking/")

        # Проверяем наличие своих броней через названия оборудования
        self.assertContains(response, "Микроскоп")
        self.assertContains(response, "Осциллограф")

        # Проверяем, что чужая бронь (на том же оборудовании) не отображается
        # Так как оба пользователя имеют доступ к "Микроскопу",
        # надежнее проверить количество записей в контексте
        self.assertEqual(len(response.context['items']), 2)