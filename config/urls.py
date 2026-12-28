from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path
from listings import views
from django.contrib.auth import views as auth_views
from django.contrib.sitemaps.views import sitemap
from django.http import HttpResponse
from listings.sitemaps import ProductListingSitemap, StaticViewSitemap

sitemaps_dict = {
    "static": StaticViewSitemap,
    "products": ProductListingSitemap,
}

def robots_txt(request):
    sitemap_url = request.build_absolute_uri("/sitemap.xml")
    content = f"User-agent: *\nAllow: /\nDisallow: /admin/\nDisallow: /my-listings/\nSitemap: {sitemap_url}\n"
    return HttpResponse(content, content_type="text/plain")
def service_worker(request):
    js_code = """
const CACHE_NAME = 'nervianmarket-pwa-v1';
const OFFLINE_URLS = ['/'];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => cache.addAll(OFFLINE_URLS))
  );
  self.skipWaiting();
});

self.addEventListener('activate', event => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener('fetch', event => {
  if (event.request.method !== 'GET') return;
  event.respondWith(
    fetch(event.request).catch(() => caches.match(event.request))
  );
});
"""
    return HttpResponse(js_code, content_type="application/javascript")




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
    path("password-reset/", auth_views.PasswordResetView.as_view(template_name="password_reset.html"), name="password_reset"),
    path("password-reset/done/", auth_views.PasswordResetDoneView.as_view(template_name="password_reset_done.html"), name="password_reset_done"),
    path("password-reset-confirm/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(template_name="password_reset_confirm.html"), name="password_reset_confirm"),
    path("password-reset-complete/", auth_views.PasswordResetCompleteView.as_view(template_name="password_reset_complete.html"), name="password_reset_complete"),
    path("api/ai-advisor/", views.ai_shopping_advisor, name="ai_shopping_advisor"),
    path("api/ai-generate-description/", views.ai_generate_description, name="ai_generate_description"),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps_dict}, name="django.contrib.sitemaps.views.sitemap"),
    path("robots.txt", robots_txt, name="robots_txt"),
    path("request-item/", views.submit_product_request, name="submit_product_request"),
    path("item/<int:pk>/quote-pdf/", views.download_quote_pdf, name="download_quote_pdf"),
    path("customer-requests/", views.customer_requests_list, name="customer_requests_list"),
    path("customer-requests/<int:pk>/toggle/", views.toggle_customer_request, name="toggle_customer_request"),
    path("customer-requests/<int:pk>/delete/", views.delete_customer_request, name="delete_customer_request"),
    path("item/<int:pk>/order/", views.place_customer_order, name="place_customer_order"),
    path("orders/", views.customer_orders_list, name="customer_orders_list"),
    path("orders/<int:pk>/status/", views.update_order_status, name="update_order_status"),
    path("service-worker.js", service_worker, name="service_worker"),










]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
