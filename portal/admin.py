from django.contrib import admin
from .models import EspaceClient, JournalConnexion


@admin.register(EspaceClient)
class EspaceClientAdmin(admin.ModelAdmin):
    list_display = ("nom", "role", "url", "actif", "ordre")
    list_editable = ("actif", "ordre")
    list_filter = ("actif",)
    search_fields = ("nom", "role", "url")


@admin.register(JournalConnexion)
class JournalConnexionAdmin(admin.ModelAdmin):
    list_display = ("date", "email", "resultat", "ip", "detail")
    list_filter = ("resultat", "date")
    search_fields = ("email", "ip")

    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
