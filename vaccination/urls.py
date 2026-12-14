from rest_framework.routers import DefaultRouter

from .views import BookingViewSet, SlotViewSet, SummaryView
from django.urls import path

router = DefaultRouter()
router.register("slots", SlotViewSet, basename="slot")
router.register("bookings", BookingViewSet, basename="booking")

urlpatterns = router.urls + [path("summary/", SummaryView.as_view(), name="summary")]
