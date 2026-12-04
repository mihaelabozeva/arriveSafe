from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from accounts.models import User, Profile


# Register your models here.
class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Contact', {'fields': ('email',)}),
    )

    inlines = [ProfileInline]

    def get_inline_instances(self, request, obj=None, **kwargs):
        if obj is None:
            return []
        return super().get_inline_instances(request, obj=obj, **kwargs)