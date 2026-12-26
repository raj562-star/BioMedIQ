from core.portals import PortalLogin
from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import path, include
from django.views.generic import TemplateView
from rest_framework.routers import DefaultRouter
from core import views as v, maintenance as mt, assistant as ai
r = DefaultRouter(); r.register("equipment", v.EquipmentAPI)
urlpatterns = [
    path("", TemplateView.as_view(template_name="home.html"), name="home"),
    path("admin/", admin.site.urls),
    path("register/", v.register, name="register"),
    path("login/", TemplateView.as_view(template_name="login_choose.html"), name="login"),
    path("login/admin/", PortalLogin.as_view(role="admin"), name="login_admin"),
    path("login/engineer/", PortalLogin.as_view(role="engineer"), name="login_engineer"),
    path("login/staff/", PortalLogin.as_view(role="staff"), name="login_staff"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("dashboard/", v.dashboard, name="dashboard"),
    path("equipment/", v.equipment_list, name="equipment"),
    path("equipment/new/", v.equipment_edit, name="equipment_new"),
    path("equipment/<int:pk>/", v.equipment_edit, name="equipment_edit"),
    path("equipment/<int:pk>/delete/", v.equipment_delete, name="equipment_delete"),
    path("requests/", mt.request_list, name="requests"),
    path("requests/new/", mt.request_new, name="request_new"),
    path("requests/<int:pk>/", mt.request_detail, name="request_detail"),
    path("manuals/", ai.manuals, name="manuals"),
    path("assistant/", ai.chat, name="chat"),
    path("api/", include(r.urls)),
]
