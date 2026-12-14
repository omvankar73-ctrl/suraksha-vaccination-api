from django.db import models


class Slot(models.Model):
    TYPE_CHOICES = ((1, "Flu"), (2, "Child"), (3, "Travel"))

    title = models.CharField(max_length=120)
    type = models.PositiveSmallIntegerField(choices=TYPE_CHOICES)
    date = models.DateField()
    seats = models.PositiveIntegerField()

    class Meta:
        ordering = ("date", "id")

    def __str__(self):
        return f"{self.title} ({self.date})"


class Booking(models.Model):
    STATUS_BOOKED = "booked"
    STATUS_CANCELLED = "cancelled"
    STATUS_CHOICES = ((STATUS_BOOKED, "Booked"), (STATUS_CANCELLED, "Cancelled"))

    slot = models.ForeignKey(Slot, on_delete=models.PROTECT, related_name="bookings")
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=10)
    qty = models.PositiveSmallIntegerField()
    home = models.BooleanField(default=False)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_BOOKED)
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.slot.title} ({self.status})"
