"""Routes de l'application doublons."""
from django.urls import path
from apps.doublons import views

urlpatterns = [
    path("", views.doublons_list, name="doublons-list"),
    path("detecter/", views.detecter_doublons, name="doublons-detecter"),
    path("fusionner/", views.fusionner_doublons, name="doublons-fusionner"),
]
