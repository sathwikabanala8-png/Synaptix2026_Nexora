from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("signup/citizen/", views.citizen_signup, name="citizen_signup"),
    path("signup/volunteer/", views.volunteer_signup, name="volunteer_signup"),
    path("login/citizen/", views.citizen_login, name="citizen_login"),
    path("login/volunteer/", views.volunteer_login, name="volunteer_login"),
    path("dashboard/citizen/", views.citizen_dashboard, name="citizen_dashboard"),
    path("dashboard/volunteer/", views.volunteer_dashboard, name="volunteer_dashboard"),
    path("verify-email/<uuid:token>/", views.verify_email, name="verify_email"),
    path("logout/", views.logout_view, name="logout"),
    path("api/stats/", views.stats_api, name="stats_api"),
]
