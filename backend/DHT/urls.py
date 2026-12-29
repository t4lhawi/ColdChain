from django.contrib.auth import views as auth_views
from django.urls import path
from . import views
from . import ai, api

urlpatterns = [
    path("api/ai/prediction/", ai.prediction, name="ai_prediction"),
    path("api/ai/history/", ai.history, name="ai_history"),
    path("api/ai/anomalies/", ai.history, {"anomalies": True}, name="ai_anomalies"),
    path("api/ai/metrics/", ai.metrics, name="ai_metrics"),
    path("login/", auth_views.LoginView.as_view(template_name="login.html"), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("incidents/", views.incidents, name="incidents"),
    path("incidents/<int:pk>/ack/", views.acquitter, name="ack"),
    path("api",api.Dlist,name='json'),
    path("api/post",api.Dhtviews.as_view(),name='json'),
    path("", views.dashboard, name="dashboard"),
    path("api/readings", views.readings),
    path("latest/", views.latest_json, name="latest_json"),
    path("graph_temp/", views.dashboard, name="graph_temp"),
    path("graph_hum/", views.dashboard, name="graph_hum"),
]
