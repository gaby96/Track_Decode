from django.contrib import admin

from .models import GameType


@admin.register(GameType)
class GameTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "code")
    readonly_fields = ("code",)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
