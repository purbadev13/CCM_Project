from django.urls import path
from . import views

urlpatterns = [
    path("api/controls/", views.get_all_controls, name="get_all_controls"),
    path("api/control-assessments/", views.get_all_control_assessments, name="get_all_control_assessments"),
    path("api/chatbot/", views.chatbot_query, name="chatbot_query"),
]
