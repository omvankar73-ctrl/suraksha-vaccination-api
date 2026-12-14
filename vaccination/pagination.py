from rest_framework.pagination import PageNumberPagination


class SlotPagination(PageNumberPagination):
    page_size = 3
