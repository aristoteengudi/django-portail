from django.urls import path
from . import views

urlpatterns = [path("", views.index, name="index"), path("callback", views.callback, name="callback"),
               path("home", views.home, name="home"), path("logout", views.deconnexion, name="logout"),
               path("aide", views.aide, name="aide")]
