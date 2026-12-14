from rest_framework.permissions import BasePermission, SAFE_METHODS


class SlotPermission(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_staff)


class BookingPermission(BasePermission):
    def has_permission(self, request, view):
        if view.action == "create":
            return True
        return bool(request.user and request.user.is_staff)
