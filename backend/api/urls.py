from django.urls import path

from . import views

urlpatterns = [
    path("codes/", views.CodesView.as_view()),
    path("search/", views.SearchView.as_view()),
    path("alerts/", views.AlertView.as_view()),
    path("alerts/<str:token>/", views.AlertCancelView.as_view()),
    path("items/<str:atc_id>/<int:fd_sn>/", views.ItemDetailView.as_view()),
]
