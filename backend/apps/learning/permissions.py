from __future__ import annotations

from rest_framework.permissions import BasePermission, IsAuthenticatedOrReadOnly, SAFE_METHODS


class IsAdminOrReadOnly(IsAuthenticatedOrReadOnly):
    """전체 관리 기능은 인증된 스태프/수퍼유저만 허용."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        return bool(user and user.is_authenticated and (user.is_staff or user.is_superuser))

