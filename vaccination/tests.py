from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import Booking, Slot
from .pricing import calculate_amount


class PricingTests(APITestCase):
    def test_pricing_rules(self):
        self.assertEqual(calculate_amount(1, 2), Decimal("1800.00"))
        self.assertEqual(calculate_amount(2, 2), Decimal("2700.00"))
        self.assertEqual(calculate_amount(3, 2), Decimal("5000.00"))
        self.assertEqual(calculate_amount(2, 2, home=True), Decimal("3100.00"))
        self.assertEqual(calculate_amount(3, 3), Decimal("6750.00"))


class APIFlowTests(APITestCase):
    def setUp(self):
        self.slots = [
            Slot.objects.create(pk=1, title="Flu Morning", type=1, date=date(2027, 1, 11), seats=6),
            Slot.objects.create(pk=2, title="Child Vaccines AM", type=2, date=date(2027, 1, 11), seats=5),
            Slot.objects.create(pk=3, title="Travel Clinic", type=3, date=date(2027, 1, 12), seats=8),
            Slot.objects.create(pk=4, title="Flu Evening", type=1, date=date(2027, 1, 10), seats=10),
            Slot.objects.create(pk=5, title="Child Vaccines PM", type=2, date=date(2027, 1, 13), seats=4),
            Slot.objects.create(pk=6, title="Travel Clinic Plus", type=3, date=date(2027, 1, 14), seats=6),
        ]
        self.staff = get_user_model().objects.create_user("staff_demo", password="assessment-pass-123", is_staff=True)
        self.token = Token.objects.create(user=self.staff)

    def booking(self, **overrides):
        values = {"slot": 1, "name": "Aman", "phone": "9876543210", "qty": 1, "home": False}
        values.update(overrides)
        return self.client.post("/api/v1/bookings/", values, format="json")

    def test_booking_prices_capacity_validation_and_cancel_flow(self):
        self.assertEqual(self.booking(slot=1, qty=2).data["amount"], "1800.00")
        self.assertEqual(self.booking(slot=2, qty=2, home=True).data["amount"], "3100.00")
        self.assertEqual(self.booking(slot=3, qty=3).data["amount"], "6750.00")
        too_many = self.booking(slot=6, qty=5)
        self.assertEqual(too_many.status_code, 400)
        self.assertEqual(too_many.data["errors"]["qty"], ["At most 4 people per booking."])
        insufficient = self.booking(slot=2, qty=4)
        self.assertEqual(insufficient.data["errors"]["qty"], ["Only 3 seats left."])
        invalid_phone = self.booking(phone="12345")
        self.assertEqual(invalid_phone.data["errors"]["phone"], ["Enter a 10-digit mobile number."])
        self.assertEqual(self.booking(qty=0).status_code, 400)

        # Q10 cancels booking 2 (the slot 2 booking), returning its two seats.
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
        cancelled = self.client.patch("/api/v1/bookings/2/", {"status": "cancelled"}, format="json")
        self.assertEqual(cancelled.status_code, 200)
        slot = self.client.get("/api/v1/slots/2/")
        self.assertEqual(slot.data["seats_left"], 5)

    def test_bookings_require_admin_token_but_creation_is_public(self):
        response = self.client.get("/api/v1/bookings/")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data["success"], False)
        self.assertEqual(self.booking().status_code, 201)
        token_response = self.client.post("/api/token/", {"username": "staff_demo", "password": "assessment-pass-123"})
        self.assertEqual(token_response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token_response.data['token']}")
        self.assertEqual(self.client.get("/api/v1/bookings/").status_code, 200)

    def test_non_staff_token_cannot_read_bookings(self):
        ordinary = get_user_model().objects.create_user("ordinary", password="ordinary-password")
        token = Token.objects.create(user=ordinary)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        response = self.client.get("/api/v1/bookings/")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.data["success"], False)

    def test_cancelled_booking_cannot_be_rebooked_beyond_remaining_capacity(self):
        first = Booking.objects.create(
            slot=self.slots[1], name="First", phone="1234567890", qty=2,
            home=False, amount=Decimal("2700.00"), status="cancelled",
        )
        Booking.objects.create(
            slot=self.slots[1], name="Second", phone="1234567891", qty=4,
            home=False, amount=Decimal("5100.00"),
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
        response = self.client.patch(f"/api/v1/bookings/{first.pk}/", {"status": "booked"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["errors"]["qty"], ["Only 1 seats left."])

    def test_slot_pagination_filter_ordering_and_permissions(self):
        page = self.client.get("/api/v1/slots/?page=2")
        self.assertEqual(page.status_code, 200)
        self.assertEqual(len(page.data["results"]), 3)
        filtered = self.client.get("/api/v1/slots/?type=2&ordering=-seats")
        self.assertEqual([r["id"] for r in filtered.data["results"]], [2, 5])
        denied = self.client.post("/api/v1/slots/", {}, format="json")
        self.assertEqual(denied.status_code, 401)

    def test_summary_only_booked_bookings_and_all_types(self):
        Booking.objects.create(slot=self.slots[0], name="One", phone="1234567890", qty=2, home=False, amount=Decimal("1800"))
        cancelled = Booking.objects.create(slot=self.slots[1], name="Two", phone="1234567890", qty=2, home=True, amount=Decimal("3100"), status="cancelled")
        Booking.objects.create(slot=self.slots[2], name="Three", phone="1234567890", qty=3, home=False, amount=Decimal("6750"))
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
        response = self.client.get("/api/v1/summary/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {"total": 8550, "by_type": [
            {"type": 1, "bookings": 1, "revenue": 1800},
            {"type": 2, "bookings": 0, "revenue": 0},
            {"type": 3, "bookings": 1, "revenue": 6750},
        ]})

    def test_not_found_uses_custom_error_structure(self):
        response = self.client.get("/api/v1/slots/999/")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["success"], False)
        self.assertEqual(response.data["status_code"], 404)
        self.assertIn("detail", response.data["errors"])

    def test_exact_q1_to_q11_assessment_sequence(self):
        # Exercise the supplied Postman sequence against fresh assessment data.
        self.assertEqual(len(self.client.get("/api/v1/slots/?page=2").data["results"]), 3)
        ordered = self.client.get("/api/v1/slots/?type=2&ordering=-seats").data["results"]
        self.assertEqual([row["id"] for row in ordered], [2, 5])
        self.assertEqual(self.booking(slot=1, name="Aman", qty=2).status_code, 201)
        bela = self.booking(slot=2, name="Bela", phone="9123456780", qty=2, home=True)
        self.assertEqual((bela.status_code, bela.data["id"], bela.data["amount"]), (201, 2, "3100.00"))
        chirag = self.booking(slot=3, name="Chirag", phone="9876500011", qty=3)
        self.assertEqual((chirag.status_code, chirag.data["amount"]), (201, "6750.00"))
        disha = self.booking(slot=2, name="Disha", phone="9988776655", qty=4)
        self.assertEqual(disha.data["errors"]["qty"], ["Only 3 seats left."])
        esha = self.booking(slot=6, name="Esha", phone="9988776655", qty=5)
        self.assertEqual(esha.data["errors"]["qty"], ["At most 4 people per booking."])
        farhan = self.booking(slot=1, name="Farhan", phone="12345")
        self.assertEqual(farhan.data["errors"]["phone"], ["Enter a 10-digit mobile number."])

        self.assertEqual(self.client.get("/api/v1/bookings/").status_code, 401)
        token_response = self.client.post("/api/token/", {
            "username": "staff_demo", "password": "assessment-pass-123",
        })
        self.assertEqual(token_response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token_response.data['token']}")
        self.assertEqual(self.client.get("/api/v1/bookings/").status_code, 200)
        cancelled = self.client.patch("/api/v1/bookings/2/", {"status": "cancelled"}, format="json")
        self.assertEqual(cancelled.data["status"], "cancelled")
        self.assertEqual(self.client.get("/api/v1/slots/2/").data["seats_left"], 5)
        summary = self.client.get("/api/v1/summary/").data
        self.assertEqual(summary["total"], 8550)
        self.assertEqual(summary["by_type"][1], {"type": 2, "bookings": 0, "revenue": 0})
