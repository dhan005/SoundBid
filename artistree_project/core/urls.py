from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from core.views import role_redirect

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('vendors/', views.vendors, name='vendors'),
    path('contact/', views.contact, name='contact'),
    path('signup/', views.signup, name='signup'),
    path("login/", auth_views.LoginView.as_view(template_name="core/login.html"), name="login"),
    path("logout/", views.logout_user, name="logout"),
    path('redirect/', views.role_redirect, name='role_redirect'),
    path("musician/profile/", views.musician, name="musician_profile"),
    path("vendor/profile/", views.vendor, name="vendor_own_profile"),  # Changed name here
    path("musician/profile/edit/", views.edit_musician_profile, name="edit_musician_profile"),
    path("vendor/profile/edit/", views.edit_vendor_profile, name="edit_vendor_profile"),
    path("dashboard/musician/", views.musician_dashboard, name="musician_dashboard"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("posts/<int:post_id>/bid/", views.submit_bid, name="submit_bid"),
    path("dashboard/vendor/", views.vendor_dashboard, name="vendor_dashboard"),
    path("dashboard/vendor/create/", views.create_post, name="create_post"),
    path("bid/<int:bid_id>/manage/", views.manage_bid, name="manage_bid"),
    path("dashboard/vendor/availability/", views.vendor_availability, name="availability_manage"),
    path('logout-page/', views.logout_page, name='logout_page'),
    path('logout-user/', views.logout_user, name='logout_user'),
    path('logout-success/', views.logout_success, name='logout_success'),
    path("musician/vendors/", views.musician_vendor_list, name="musician_vendor_list"),
    path("vendor/<int:vendor_id>/", views.vendor_profile, name="vendor_profile"),  # Public profile
    path("vendor/availability/delete/<int:availability_id>/", views.delete_availability, name="delete_availability"),
    #availability links
    path("availability/<int:availability_id>/bid/", views.submit_availability_bid, name="submit_availability_bid"),
    path("availability-bid/<int:bid_id>/cancel/", views.cancel_availability_bid, name="cancel_availability_bid"),
    path("availability-bid/<int:bid_id>/manage/", views.manage_availability_bid, name="manage_availability_bid"),
    path("availability-bid/<int:bid_id>/respond/", views.respond_to_audition, name="respond_to_audition"),
    path("musician/<int:musician_id>/", views.musician_profile, name="musician_profile"),
    #addopenai - sona
    path('sona/', views.sona_chat, name='sona_chat'),
    path('api/sona/', views.sona_api, name='sona_api'),
]