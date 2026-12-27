from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path
from listings import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.home, name="home"),
    path("item/<int:pk>/", views.listing_detail, name="listing_detail"),
    path("register/", views.register_seller, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("my-listings/", views.my_listings, name="my_listings"),
    path("post-ad/", views.create_listing, name="create_listing"),
    path("edit-ad/<int:pk>/", views.edit_listing, name="edit_listing"),
    path("toggle-sold/<int:pk>/", views.toggle_sold_listing, name="toggle_sold_listing"),
    path("delete-ad/<int:pk>/", views.delete_listing, name="delete_listing"),
    path("profile/edit/", views.edit_profile, name="edit_profile"),
    path("shop/<str:username>/", views.seller_storefront, name="seller_storefront"),


]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
