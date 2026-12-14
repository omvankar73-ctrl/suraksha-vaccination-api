from decimal import Decimal

from django.db.models import Count, Sum
from rest_framework import filters, viewsets
from rest_framework.permissions import AllowAny, IsAdminUser, SAFE_METHODS
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Booking, Slot
from .pagination import SlotPagination
from .serializers import BookingSerializer, SlotSerializer


class SlotViewSet(viewsets.ModelViewSet):
    serializer_class = SlotSerializer
    pagination_class = SlotPagination
    filter_backends = (filters.OrderingFilter,)
    ordering_fields = ("seats", "date")
    ordering = ("date", "id")

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [AllowAny()]
        return [IsAdminUser()]

    def get_queryset(self):
        queryset = Slot.objects.all()
        slot_type = self.request.query_params.get("type")
        if slot_type in {"1", "2", "3"}:
            queryset = queryset.filter(type=int(slot_type))
        return queryset


class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.select_related("slot").all()
    serializer_class = BookingSerializer

    def get_permissions(self):
        if self.action == "create":
            return [AllowAny()]
        return [IsAdminUser()]


def json_money(value):
    value = value or Decimal("0.00")
    if value == value.to_integral_value():
        return int(value)
    return float(value)


class SummaryView(APIView):
    permission_classes = (IsAdminUser,)

    def get(self, request):
        rows = Booking.objects.filter(status=Booking.STATUS_BOOKED).values("slot__type").annotate(
            bookings=Count("id"), revenue=Sum("amount")
        )
        totals = {row["slot__type"]: row for row in rows}
        by_type = []
        overall = Decimal("0.00")
        for vaccine_type in (1, 2, 3):
            row = totals.get(vaccine_type)
            revenue = row["revenue"] if row else Decimal("0.00")
            overall += revenue
            by_type.append({
                "type": vaccine_type,
                "bookings": row["bookings"] if row else 0,
                "revenue": json_money(revenue),
            })
        return Response({"total": json_money(overall), "by_type": by_type})
