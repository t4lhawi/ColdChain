from django.urls import path
from . import views
from . import api

urlpatterns = [
    path("api",api.Dlist,name='json'),
    path("api/post",api.Dhtviews.as_view(),name='json'),
    path("", views.dashboard, name="dashboard"),
    path("api/readings", views.readings),
    path("latest/", views.latest_json, name="latest_json"),
    path("graph_temp/", views.dashboard, name="graph_temp"),
    path("graph_hum/", views.dashboard, name="graph_hum"),
    ]
