from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.text import slugify
from .models import ProductRequest


ZAMBIA_CITIES = [
    ("Lusaka", "Lusaka"),
    ("Kitwe", "Kitwe"),
    ("Ndola", "Ndola"),
    ("Livingstone", "Livingstone"),
    ("Kabwe", "Kabwe"),
    ("Chingola", "Chingola"),
    ("Mufulira", "Mufulira"),
    ("Luanshya", "Luanshya"),
    ("Chipata", "Chipata"),
    ("Solwezi", "Solwezi"),
    ("Kasama", "Kasama"),
    ("Other", "Other Town"),
]

CONDITION_CHOICES = [
    ("new", "Brand New"),
    ("used", "Used - Good Condition"),
    ("refurbished", "Refurbished"),
]

class SellerUser(AbstractUser):
    business_name = models.CharField(max_length=150, blank=True, null=True)
    phone = models.CharField(max_length=20, help_text="e.g. 0977123456 or +260977123456")
    whatsapp_number = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        help_text="Include country code without +, e.g. 260977123456"
    )
    city = models.CharField(max_length=50, choices=ZAMBIA_CITIES, default="Lusaka")
    is_verified_seller = models.BooleanField(default=False)

    @property
    def clean_whatsapp(self):
        raw = (self.whatsapp_number or self.phone or "").strip().replace("+", "").replace(" ", "").replace("-", "")
        if raw.startswith("0") and len(raw) == 10:
            raw = "260" + raw[1:]
        return raw

    def __str__(self):
        return self.business_name or self.username

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    icon_class = models.CharField(max_length=50, default="fas fa-tag", help_text="FontAwesome class, e.g. fas fa-solar-panel")

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class ProductListing(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending Approval"),
        ("approved", "Active / Published"),
        ("sold", "Sold"),
        ("rejected", "Rejected"),
    ]
    STOCK_STATUS_CHOICES = [
        ("in_stock", "In Stock"),
        ("limited", "Limited Stock"),
        ("preorder", "Pre-Order / Special Order"),
    ]
    DELIVERY_CHOICES = [
        ("lusaka_nationwide", "Lusaka Delivery & Nationwide Courier"),
        ("lusaka_only", "Same-Day Lusaka Delivery"),
        ("pickup_only", "Shop Pickup Only"),
    ]

    # ... keep all your existing fields (seller, category, title, price, etc.) right here ...

    stock_status = models.CharField(
        max_length=20,
        choices=STOCK_STATUS_CHOICES,
        default="in_stock",
    )
    delivery_option = models.CharField(
        max_length=30,
        choices=DELIVERY_CHOICES,
        default="lusaka_nationwide",
    )

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse("listing_detail", args=[self.pk])


    seller = models.ForeignKey(SellerUser, on_delete=models.CASCADE, related_name="listings")
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name="listings")
    title = models.CharField(max_length=200)
    description = models.TextField()
    price = models.DecimalField(max_digits=12, decimal_places=2)
    is_negotiable = models.BooleanField(default=True)
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES, default="new")
    city = models.CharField(max_length=50, choices=ZAMBIA_CITIES, default="Lusaka")
    area = models.CharField(max_length=100, blank=True, null=True, help_text="e.g. Munali, Kabulonga, Woodlands")

    main_image = models.ImageField(upload_to="marketplace/products/")

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="approved")
    is_featured = models.BooleanField(default=False, help_text="Pin to top of homepage")
    views_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_featured", "-created_at"]

    def __str__(self):
        return f"{self.title} - K{self.price}"

class ProductImage(models.Model):
    listing = models.ForeignKey(ProductListing, on_delete=models.CASCADE, related_name="extra_images")
    image = models.ImageField(upload_to="marketplace/products/gallery/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Extra image for {self.listing.title}"
class ProductRequest(models.Model):
    item_name = models.CharField(max_length=200)
    budget_zmw = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    city = models.CharField(max_length=50, choices=ZAMBIA_CITIES, default="Lusaka")
    customer_whatsapp = models.CharField(max_length=30)
    details = models.TextField(blank=True)
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.item_name} ({self.city}) - {self.customer_whatsapp}"
class CustomerOrder(models.Model):
    PAYMENT_METHOD_CHOICES = [
        ("airtel_money", "Airtel Money"),
        ("mtn_momo", "MTN MoMo"),
        ("bank_transfer", "Bank Transfer"),
        ("cod_lusaka", "Cash on Delivery (Lusaka Only)"),
    ]
    PAYMENT_TYPE_CHOICES = [
        ("full", "Full Payment"),
        ("deposit", "Booking Deposit"),
    ]
    ORDER_STATUS_CHOICES = [
        ("pending", "Pending Verification"),
        ("paid", "Payment Confirmed"),
        ("delivered", "Delivered / Completed"),
        ("cancelled", "Cancelled"),
    ]

    listing = models.ForeignKey(ProductListing, on_delete=models.CASCADE, related_name="orders")
    customer_name = models.CharField(max_length=120)
    customer_whatsapp = models.CharField(max_length=30)
    delivery_city = models.CharField(max_length=50, choices=ZAMBIA_CITIES, default="Lusaka")
    delivery_address = models.CharField(max_length=255, blank=True)
    quantity = models.PositiveIntegerField(default=1)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default="airtel_money")
    payment_type = models.CharField(max_length=20, choices=PAYMENT_TYPE_CHOICES, default="full")
    amount_paid_zmw = models.DecimalField(max_digits=12, decimal_places=2)
    transaction_reference = models.CharField(max_length=120, blank=True, help_text="Mobile Money Txn ID or Bank Ref")
    payment_proof = models.ImageField(upload_to="payment_proofs/", blank=True, null=True)
    status = models.CharField(max_length=20, choices=ORDER_STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.pk} - {self.customer_name} ({self.listing.title})"

    @property
    def order_code(self):
        return f"ORD-{self.pk:04d}"

