import re

from django.db import transaction
from django.db.models import Sum
from rest_framework import serializers

from .models import Booking, Slot
from .pricing import calculate_amount


def seats_left_for(slot):
    used = slot.bookings.filter(status=Booking.STATUS_BOOKED).aggregate(
        total=Sum("qty")
    )["total"] or 0
    return max(0, slot.seats - used)


class SlotSerializer(serializers.ModelSerializer):
    seats_left = serializers.SerializerMethodField()

    class Meta:
        model = Slot
        fields = ("id", "title", "type", "date", "seats", "seats_left")
        read_only_fields = ("seats_left",)

    def get_seats_left(self, slot):
        return seats_left_for(slot)


class BookingSerializer(serializers.ModelSerializer):
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    seats_left = serializers.SerializerMethodField()
    status = serializers.ChoiceField(choices=Booking.STATUS_CHOICES, default=Booking.STATUS_BOOKED)

    class Meta:
        model = Booking
        fields = ("id", "slot", "name", "phone", "qty", "home", "amount", "status", "created", "seats_left")
        read_only_fields = ("id", "amount", "created", "seats_left")

    def get_seats_left(self, booking):
        return seats_left_for(booking.slot)

    def validate_phone(self, value):
        if re.fullmatch(r"\d{10}", value) is None:
            raise serializers.ValidationError("Enter a 10-digit mobile number.")
        return value

    def validate_qty(self, value):
        if value < 1:
            raise serializers.ValidationError("Ensure this value is greater than or equal to 1.")
        if value > 4:
            raise serializers.ValidationError("At most 4 people per booking.")
        return value

    def validate(self, attrs):
        # Check the quantity cap before capacity, as required by assessment Q7.
        qty = attrs.get("qty")
        if qty is not None and qty > 4:
            raise serializers.ValidationError({"qty": ["At most 4 people per booking."]})
        slot = attrs.get("slot", self.instance.slot if self.instance else None)
        qty = qty if qty is not None else (self.instance.qty if self.instance else None)
        status = attrs.get("status", self.instance.status if self.instance else Booking.STATUS_BOOKED)
        if slot is not None and qty is not None and status == Booking.STATUS_BOOKED:
            remaining = seats_left_for(slot)
            # A currently booked record is already included in the seat count.
            if self.instance and self.instance.status == Booking.STATUS_BOOKED and self.instance.slot_id == slot.pk:
                remaining += self.instance.qty
            if qty > remaining:
                raise serializers.ValidationError({"qty": [f"Only {remaining} seats left."]})
        return attrs

    def create(self, validated_data):
        # Recheck while holding a transaction lock so another request cannot
        # take the remaining seats between validation and insert.
        with transaction.atomic():
            slot = Slot.objects.select_for_update().get(pk=validated_data["slot"].pk)
            remaining = seats_left_for(slot)
            qty = validated_data["qty"]
            if qty > remaining:
                raise serializers.ValidationError({"qty": [f"Only {remaining} seats left."]})
            validated_data["slot"] = slot
            validated_data["amount"] = calculate_amount(slot.type, qty, validated_data.get("home", False))
            return super().create(validated_data)
