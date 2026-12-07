from rest_framework.permissions import BasePermission


class IsOwner(BasePermission):
    """Only the owner of an object may touch it."""

    def has_object_permission(self, request, view, obj):
        return obj.owner_id == request.user.id