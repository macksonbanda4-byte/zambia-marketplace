from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import SellerUser, Category, ProductListing, ProductImage

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 3

@admin.register(SellerUser)
class SellerUserAdmin(UserAdmin):
    list_display = ("username", "business_name", "phone", "city", "is_verified_seller", "is_staff")
    fieldsets = UserAdmin.fieldsets + (
        ("Seller Profile", {"fields": ("business_name", "phone", "whatsapp_number", "city", "is_verified_seller")}),
    )

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "icon_class")
    prepopulated_fields = {"slug": ("name",)}

@admin.register(ProductListing)
class ProductListingAdmin(admin.ModelAdmin):
    list_display = ("title", "seller", "category", "price", "city", "status", "is_featured", "created_at")
    list_filter = ("status", "is_featured", "category", "city", "condition")
    search_fields = ("title", "description", "seller__username", "seller__business_name")
    list_editable = ("status", "is_featured")
    inlines = [ProductImageInline]
