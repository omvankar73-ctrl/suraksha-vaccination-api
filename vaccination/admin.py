from django.contrib import admin

from .models import Booking, Slot


@admin.register(Slot)
class SlotAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "type", "date", "seats")
    search_fields = ("title",)
    list_filter = ("type", "date")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "phone", "slot", "qty", "amount", "status", "created")
    search_fields = ("name", "phone", "slot__title")
    list_filter = ("status", "home", "slot__type", "created")
