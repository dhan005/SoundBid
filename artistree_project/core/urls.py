from django.urls import path
from . import views
from django.contrib.auth import views as auth_views #use to authenticate when users login
from core.views import role_redirect



urlpatterns = [
path('', views.home, name='home'),
path('about/', views.about, name='about'),
path('vendors/', views.vendors, name='vendors'),
path('contact/', views.contact, name='contact'),
path('signup/', views.signup, name='signup'),
path("login/", auth_views.LoginView.as_view(template_name="core/login.html"), name="login"),
path("logout/", auth_views.LogoutView.as_view(), name="logout"),
path('redirect/', views.role_redirect, name='role_redirect'),
path("musician/profile/",views.musician, name="musician_profile"),
path("vendor/profile/",views.vendor, name="vendor_profile"),
path("musician/profile/edit/", views.edit_musician_profile, name="edit_musician_profile"),
path("vendor/profile/edit/", views.edit_vendor_profile, name="edit_vendor_profile"),
path("dashboard/musician/", views.musician_dashboard, name="musician_dashboard"),
path("posts/<int:post_id>/bid/", views.submit_bid, name="submit_bid"),
path("dashboard/vendor/", views.vendor_dashboard, name="vendor_dashboard"),
path("dashboard/vendor/create/", views.create_post, name="create_post"),
path("bid/<int:bid_id>/manage/", views.manage_bid, name="manage_bid"),
path("dashboard/vendor/availability/", views.availability_manage, name="availability_manage"),
]