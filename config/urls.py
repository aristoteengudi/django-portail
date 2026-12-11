from django.conf import settings
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Portail : gestion"
admin.site.site_title = "Portail"
urlpatterns = [path(settings.ADMIN_URL, admin.site.urls), path("", include("portal.urls"))]
