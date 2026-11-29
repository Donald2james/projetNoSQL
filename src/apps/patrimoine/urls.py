"""Routes de l'application patrimoine (récits et documents)."""
from django.urls import path
from apps.patrimoine import views

urlpatterns = [
    path("recits/", views.recits_list_create, name="patrimoine-recits"),
    path("recits/<str:recit_id>/", views.recit_detail, name="patrimoine-recit-detail"),
    path("documents/", views.documents_list_create, name="patrimoine-documents"),
]
