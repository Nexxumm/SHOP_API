from rest_framework.permissions import BasePermission

class IsShopkeeper(BasePermission):

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_staff)
