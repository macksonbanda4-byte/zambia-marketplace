from urllib.parse import quote
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, F, Count
from django.shortcuts import render, redirect, get_object_or_404
from .models import Category, ProductListing, ProductImage, ZAMBIA_CITIES
from .forms import SellerRegistrationForm, SellerLoginForm, ProductListingForm
from .forms import SellerRegistrationForm, SellerLoginForm, ProductListingForm, SellerProfileForm
from .models import SellerUser, Category, ProductListing, ProductImage, ZAMBIA_CITIES
from decimal import Decimal, InvalidOperation
from django.http import HttpResponseForbidden
import json
import os
import re
import urllib.request
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.urls import reverse
from .models import ProductReques
from django.conf import settings
import io
from datetime import timedelta
from django.http import FileResponse
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from .models import Category, CustomerOrder, ProductImage, ProductListing, ProductRequest, SellerUser, ZAMBIA_CITIES
from .models import ProductRequest





def home(request):
    categories = Category.objects.annotate(
        active_count=Count("listings", filter=Q(listings__status="approved"))
    )

    listings_qs = (
        ProductListing.objects.filter(status="approved")
        .select_related("seller", "category")
    )

    selected_category = request.GET.get("category", "")
    selected_city = request.GET.get("city", "")
    selected_condition = request.GET.get("condition", "")
    min_price = request.GET.get("min_price", "").strip()
    max_price = request.GET.get("max_price", "").strip()
    sort_by = request.GET.get("sort", "newest")
    query = request.GET.get("q", "").strip()

    active_category_obj = None
    if selected_category:
        active_category_obj = Category.objects.filter(slug=selected_category).first()
        if active_category_obj:
            listings_qs = listings_qs.filter(category=active_category_obj)

    if selected_city:
        listings_qs = listings_qs.filter(city=selected_city)

    if selected_condition:
        listings_qs = listings_qs.filter(condition=selected_condition)

    if min_price:
        try:
            listings_qs = listings_qs.filter(price__gte=Decimal(min_price))
        except InvalidOperation:
            min_price = ""

    if max_price:
        try:
            listings_qs = listings_qs.filter(price__lte=Decimal(max_price))
        except InvalidOperation:
            max_price = ""

    if query:
        listings_qs = listings_qs.filter(
            Q(title__icontains=query) |
            Q(description__icontains=query) |
            Q(area__icontains=query) |
            Q(seller__business_name__icontains=query)
        )

    if sort_by == "price_asc":
        listings_qs = listings_qs.order_by("-is_featured", "price", "-created_at")
    elif sort_by == "price_desc":
        listings_qs = listings_qs.order_by("-is_featured", "-price", "-created_at")
    else:
        sort_by = "newest"
        listings_qs = listings_qs.order_by("-is_featured", "-created_at")

    paginator = Paginator(listings_qs, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "home.html",
        {
            "categories": categories,
            "page_obj": page_obj,
            "cities": [c[0] for c in ZAMBIA_CITIES],
            "selected_category": selected_category,
            "active_category_obj": active_category_obj,
            "selected_city": selected_city,
            "selected_condition": selected_condition,
            "min_price": min_price,
            "max_price": max_price,
            "sort_by": sort_by,
            "query": query,
        },
    )


def listing_detail(request, pk):
    listing = get_object_or_404(
        ProductListing.objects.select_related("seller", "category").prefetch_related("extra_images"),
        pk=pk,
    )
        # Count only 1 view per visitor browser session
    viewed_key = f"viewed_listing_{pk}"
    if not request.session.get(viewed_key):
        ProductListing.objects.filter(pk=pk).update(views_count=F("views_count") + 1)
        request.session[viewed_key] = True


    wa_number = listing.seller.clean_whatsapp
    wa_text = quote(
        f"Hello {listing.seller}, I saw your listing '{listing.title}' (K {listing.price:,.2f}) on NervianMarket. Is it still available?"
    )
    whatsapp_url = ("https://wa.me" + f"/{wa_number}?text={wa_text}") if wa_number else ""

    listing_full_url = request.build_absolute_uri()
    share_text = quote(f"Check out {listing.title} for K {listing.price:,.2f} on NervianMarket: {listing_full_url}")
    share_whatsapp_url = "https://wa.me" + f"/?text={share_text}"


    related_listings = (
        ProductListing.objects.filter(status="approved", category=listing.category)
        .exclude(pk=listing.pk)[:4]
    )

    return render(
        request,
        "listing_detail.html",
        {
            "listing": listing,
            "whatsapp_url": whatsapp_url,
            "share_whatsapp_url": share_whatsapp_url,
            "related_listings": related_listings,
            "store_airtel": settings.STORE_AIRTEL_MONEY,
            "store_mtn": settings.STORE_MTN_MOMO,
            "store_bank": settings.STORE_BANK_DETAILS,
            "cities": [c[0] for c in ZAMBIA_CITIES],
        },
    )

def register_seller(request):
    if request.user.is_authenticated:
        return redirect("my_listings")

    if request.method == "POST":
        form = SellerRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Welcome! Your seller account is ready—post your first product below.")
            return redirect("create_listing")
    else:
        form = SellerRegistrationForm()

    return render(request, "register.html", {"form": form})


def login_view(request):
    if request.method == "POST":
        form = SellerLoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect(request.GET.get("next") or "my_listings")
    else:
        form = SellerLoginForm()

    return render(request, "login.html", {"form": form})


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("home")


@login_required
def my_listings(request):
    user_listings = (
        ProductListing.objects.filter(seller=request.user)
        .select_related("category")
        .order_by("-created_at")
    )
    return render(request, "my_listings.html", {"listings": user_listings})


@login_required
def create_listing(request):
    if request.method == "POST":
        form = ProductListingForm(request.POST, request.FILES)
        if form.is_valid():
            listing = form.save(commit=False)
            listing.seller = request.user
            listing.save()

            # Save up to 4 optional gallery images
            extra_files = request.FILES.getlist("extra_images")[:4]
            for img_file in extra_files:
                ProductImage.objects.create(listing=listing, image=img_file)

            messages.success(request, f"Your product '{listing.title}' is now live on the marketplace!")
            return redirect("listing_detail", pk=listing.pk)
    else:
        form = ProductListingForm(initial={"city": request.user.city})

    return render(request, "listing_form.html", {"form": form, "is_edit": False})


@login_required
def edit_listing(request, pk):
    listing = get_object_or_404(ProductListing, pk=pk, seller=request.user)
    if request.method == "POST":
        form = ProductListingForm(request.POST, request.FILES, instance=listing)
        if form.is_valid():
            form.save()
            extra_files = request.FILES.getlist("extra_images")[:4]
            for img_file in extra_files:
                ProductImage.objects.create(listing=listing, image=img_file)

            messages.success(request, "Listing updated successfully.")
            return redirect("my_listings")
    else:
        form = ProductListingForm(instance=listing)

    return render(request, "listing_form.html", {"form": form, "listing": listing, "is_edit": True})


@login_required
def toggle_sold_listing(request, pk):
    listing = get_object_or_404(ProductListing, pk=pk, seller=request.user)
    if request.method == "POST":
        listing.status = "approved" if listing.status == "sold" else "sold"
        listing.save(update_fields=["status"])
        messages.success(request, f"Listing status updated to {listing.get_status_display()}.")
    return redirect("my_listings")


@login_required
def delete_listing(request, pk):
    listing = get_object_or_404(ProductListing, pk=pk, seller=request.user)
    if request.method == "POST":
        listing.delete()
        messages.success(request, "Listing deleted.")
    return redirect("my_listings")
@login_required
def edit_profile(request):
    if request.method == "POST":
        form = SellerProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your seller profile and contact numbers have been updated.")
            return redirect("my_listings")
    else:
        form = SellerProfileForm(instance=request.user)

    return render(request, "edit_profile.html", {"form": form})
def seller_storefront(request, username):
    seller = get_object_or_404(SellerUser, username=username)
    listings_qs = (
        ProductListing.objects.filter(seller=seller, status="approved")
        .select_related("category")
        .order_by("-is_featured", "-created_at")
    )

    paginator = Paginator(listings_qs, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    wa_number = seller.clean_whatsapp
    wa_text = quote(f"Hello {seller}, I am browsing your shop on NervianMarket and would like to inquire about your products.")
    whatsapp_url = ("https://wa.me" + f"/{wa_number}?text={wa_text}") if wa_number else ""

    return render(
        request,
        "seller_storefront.html",
        {
            "seller": seller,
            "page_obj": page_obj,
            "total_active": listings_qs.count(),
            "whatsapp_url": whatsapp_url,
        },
    )

def register_seller(request):
    messages.info(request, "Public seller registration is currently closed. Contact the administrator.")
    return redirect("home")

@login_required
def my_listings(request):
    if not request.user.is_staff:
        return HttpResponseForbidden("Only authorized store administrators can manage listings.")
    user_listings = (
        ProductListing.objects.filter(seller=request.user)
        .select_related("category")
        .order_by("-created_at")
    )
    return render(request, "my_listings.html", {"listings": user_listings})

@login_required
def create_listing(request):
    if not request.user.is_staff:
        return HttpResponseForbidden("Only authorized store administrators can post products.")
    if request.method == "POST":
        form = ProductListingForm(request.POST, request.FILES)
        if form.is_valid():
            listing = form.save(commit=False)
            listing.seller = request.user
            listing.save()

            extra_files = request.FILES.getlist("extra_images")[:4]
            for img_file in extra_files:
                ProductImage.objects.create(listing=listing, image=img_file)

            messages.success(request, f"Your product '{listing.title}' is now live!")
            return redirect("listing_detail", pk=listing.pk)
    else:
        form = ProductListingForm(initial={"city": request.user.city})

    return render(request, "listing_form.html", {"form": form, "is_edit": False})

@login_required
def edit_listing(request, pk):
    if not request.user.is_staff:
        return HttpResponseForbidden("Only authorized store administrators can edit products.")
    listing = get_object_or_404(ProductListing, pk=pk)
    if request.method == "POST":
        form = ProductListingForm(request.POST, request.FILES, instance=listing)
        if form.is_valid():
            form.save()
            extra_files = request.FILES.getlist("extra_images")[:4]
            for img_file in extra_files:
                ProductImage.objects.create(listing=listing, image=img_file)

            messages.success(request, "Listing updated successfully.")
            return redirect("my_listings")
    else:
        form = ProductListingForm(instance=listing)

    return render(request, "listing_form.html", {"form": form, "listing": listing, "is_edit": True})

@login_required
def toggle_sold_listing(request, pk):
    if not request.user.is_staff:
        return HttpResponseForbidden("Only authorized store administrators can update products.")
    listing = get_object_or_404(ProductListing, pk=pk)
    if request.method == "POST":
        listing.status = "approved" if listing.status == "sold" else "sold"
        listing.save(update_fields=["status"])
        messages.success(request, f"Listing status updated to {listing.get_status_display()}.")
    return redirect("my_listings")

@login_required
def delete_listing(request, pk):
    if not request.user.is_staff:
        return HttpResponseForbidden("Only authorized store administrators can delete products.")
    listing = get_object_or_404(ProductListing, pk=pk)
    if request.method == "POST":
        listing.delete()
        messages.success(request, "Listing deleted.")
    return redirect("my_listings")
@login_required
def my_listings(request):
    if not request.user.is_staff:
        return HttpResponseForbidden("Only authorized store administrators can manage listings.")
    user_listings = (
        ProductListing.objects.all()
        .select_related("category", "seller")
        .order_by("-created_at")
    )
    return render(request, "my_listings.html", {"listings": user_listings})

@require_POST
def ai_shopping_advisor(request):
    try:
        body = json.loads(request.body.decode("utf-8"))
        user_question = body.get("question", "").strip()
    except Exception:
        return JsonResponse({"error": "Invalid request."}, status=400)

    if not user_question:
        return JsonResponse({"error": "Please enter a question."}, status=400)

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return JsonResponse({
            "reply": "Our AI Shopping Advisor is currently being configured. Please browse our products above or chat with us directly on WhatsApp!",
            "recommended_products": []
        })

    live_products = list(
        ProductListing.objects.filter(status="approved")
        .select_related("category")
        .values("id", "title", "price", "city", "condition", "category__name", "description")[:40]
    )

    catalog_lines = [
        f"ID:{p['id']} | {p['title']} | Category: {p['category__name'] or 'General'} | Price: K {p['price']:,.2f} | Condition: {p['condition']} | Location: {p['city']} | Details: {p['description'][:180]}"
        for p in live_products
    ]
    catalog_text = "\n".join(catalog_lines) if catalog_lines else "No products currently listed."

    prompt = f"""You are NervianMarket's helpful AI Shopping & Solar Advisor in Lusaka, Zambia.
A customer asked: "{user_question}"

Here is NervianMarket's CURRENT LIVE INVENTORY:
{catalog_text}

Instructions:
1. NervianMarket is a general marketplace across Zambia covering electronics, phones & laptops, solar & energy, vehicles, construction & hardware, home & furniture, fashion/clothing, and more. Never claim that NervianMarket specializes only in solar.
2. Give a helpful, friendly, concise answer (3-4 short sentences max) using ZMW (K) for currency.
3. Only include product IDs in "product_ids" if they genuinely match what the customer is looking for. If nothing in the CURRENT LIVE INVENTORY matches their request (for example, if they ask for clothes and none are listed yet), leave "product_ids" as [] (empty), do NOT push unrelated products, and politely let them know those items aren't listed yet while inviting them to check back soon or message NervianMarket on WhatsApp for sourcing/special orders.
4. Return ONLY valid JSON in this exact format (no markdown fences):
{{"reply": "Your helpful response here", "product_ids": []}}"""

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.3,
            "maxOutputTokens": 1500,
            "responseMimeType": "application/json",
        },
    }


    host = "generativelanguage" + ".googleapis.com"
    models_to_try = [
        "gemini-2.5-flash-lite",
        "gemini-3-flash-preview",
        "gemini-2.0-flash",
    ]

    reply_text = ""
    rec_ids = []
    last_error = None

    for model_name in models_to_try:
        url = f"https://{host}/v1beta/models/{model_name}:generateContent?key={api_key}"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                raw_text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                match = re.search(r"\{.*\}", raw_text, re.DOTALL)
                if match:
                    parsed = json.loads(match.group(0))
                    reply_text = parsed.get("reply", "")
                    rec_ids = parsed.get("product_ids", [])
                else:
                    reply_text = raw_text
                    rec_ids = []
                last_error = None
                break
        except Exception as exc:
            last_error = exc
            continue

    if last_error is not None:
        print("Gemini AI Advisor error:", repr(last_error))
        return JsonResponse({
            "reply": "Sorry, I couldn't process that right now. Please browse our products or message us on WhatsApp for quick help!",
            "recommended_products": []
        })

    matched_products = []
    if rec_ids:
        qs = ProductListing.objects.filter(status="approved", pk__in=rec_ids)
        for item in qs:
            matched_products.append({
                "id": item.pk,
                "title": item.title,
                "price": f"K {item.price:,.2f}",
                "city": item.city,
                "image": item.main_image.url if item.main_image else "",
                "url": reverse("listing_detail", args=[item.pk]),
            })


    return JsonResponse({
        "reply": reply_text,
        "recommended_products": matched_products,
    })
@login_required
@require_POST
def ai_generate_description(request):
    if not request.user.is_staff:
        return JsonResponse({"error": "Unauthorized"}, status=403)

    try:
        body = json.loads(request.body.decode("utf-8"))
        title = body.get("title", "").strip()
        category = body.get("category", "").strip()
        condition = body.get("condition", "").strip()
        notes = body.get("notes", "").strip()
    except Exception:
        return JsonResponse({"error": "Invalid request."}, status=400)

    if not title:
        return JsonResponse({"error": "Please type a product title first."}, status=400)

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return JsonResponse({"error": "GEMINI_API_KEY is not set on the server."}, status=500)

    prompt = f"""You are an expert e-commerce copywriter for NervianMarket in Zambia.
Write a clean, persuasive, easy-to-read product description for a listing with these details:
- Product Title: {title}
- Category: {category or 'General'}
- Condition: {condition or 'Brand New'}
- Seller Notes / Specs: {notes or 'None provided'}

Instructions:
1. Start with 1–2 engaging sentences highlighting the main benefit for a buyer in Zambia.
2. Follow with 4–6 concise bullet points (using "• ") listing key features, specs, or what's included.
3. End with a short friendly call-to-action inviting the buyer to chat on WhatsApp or call to confirm availability and delivery/pickup in Zambia.
4. Keep the tone trustworthy, clear, and natural. Do not invent fake warranty lengths or fake specs not implied by the title/notes. Return plain text only (no markdown bold asterisks **)."""

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.4, "maxOutputTokens": 800},
    }

    host = "generativelanguage" + ".googleapis.com"
    models_to_try = [
        "gemini-2.5-flash-lite",
        "gemini-3-flash-preview",
        "gemini-2.0-flash",
    ]

    for model_name in models_to_try:
        url = f"https://{host}/v1beta/models/{model_name}:generateContent?key={api_key}"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                description_text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                return JsonResponse({"description": description_text})
        except Exception:
            continue

    return JsonResponse({"error": "AI generator is busy right now. Please try again in a moment."}, status=502)


@require_POST
def submit_product_request(request):
    item_name = request.POST.get("item_name", "").strip()
    budget_raw = request.POST.get("budget_zmw", "").strip()
    city = request.POST.get("city", "Lusaka").strip()
    whatsapp = request.POST.get("customer_whatsapp", "").strip()
    details = request.POST.get("details", "").strip()

    if not item_name or not whatsapp:
        messages.error(request, "Please enter the item name and your WhatsApp number.")
        return redirect("home")

    budget_val = None
    if budget_raw:
        try:
            budget_val = Decimal(budget_raw)
        except InvalidOperation:
            budget_val = None

    ProductRequest.objects.create(
        item_name=item_name,
        budget_zmw=budget_val,
        city=city,
        customer_whatsapp=whatsapp,
        details=details,
    )
    messages.success(
        request,
        f"Request received for '{item_name}'! Our Lusaka sourcing team will contact you on WhatsApp ({whatsapp}) shortly."
    )
    return redirect("home")

def download_quote_pdf(request, pk):
    listing = get_object_or_404(ProductListing, pk=pk, status="approved")
    buffer = io.BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    # Header Banner
    p.setFillColorRGB(0.09, 0.53, 0.33)
    p.rect(0, height - 95, width, 95, fill=1, stroke=0)

    p.setFillColor(colors.white)
    p.setFont("Helvetica-Bold", 20)
    p.drawString(45, height - 45, "NervianMarket")
    p.setFont("Helvetica", 10)
    p.drawString(45, height - 65, "Official Proforma Price Quotation | Lusaka, Zambia")

    p.setFont("Helvetica-Bold", 12)
    p.drawRightString(width - 45, height - 45, f"QUOTE #NM-{listing.pk:04d}")
    p.setFont("Helvetica", 9)
    today = timezone.localdate()
    valid_until = today + timedelta(days=7)
    p.drawRightString(width - 45, height - 62, f"Date: {today.strftime('%d %b %Y')}")
    p.drawRightString(width - 45, height - 76, f"Valid Until: {valid_until.strftime('%d %b %Y')}")

    # Seller & Product Info
    y = height - 135
    p.setFillColor(colors.black)
    p.setFont("Helvetica-Bold", 11)
    p.drawString(45, y, "SUPPLIER DETAILS")
    p.setFont("Helvetica", 10)
    p.drawString(45, y - 18, f"Business: {listing.seller}")
    p.drawString(45, y - 34, f"Location: {listing.city}{', ' + listing.area if listing.area else ''}")
    p.drawString(45, y - 50, f"Phone / WhatsApp: {listing.seller.phone}")

    # Table Header
    y -= 90
    p.setFillColorRGB(0.94, 0.96, 0.97)
    p.rect(45, y - 22, width - 90, 24, fill=1, stroke=0)
    p.setFillColor(colors.black)
    p.setFont("Helvetica-Bold", 10)
    p.drawString(55, y - 14, "ITEM DESCRIPTION")
    p.drawString(330, y - 14, "CONDITION")
    p.drawRightString(width - 55, y - 14, "AMOUNT (ZMW)")

    # Item Row
    y -= 48
    p.setFont("Helvetica-Bold", 11)
    p.drawString(55, y, listing.title[:48])
    p.setFont("Helvetica", 10)
    p.drawString(330, y, listing.get_condition_display())
    p.setFont("Helvetica-Bold", 11)
    p.drawRightString(width - 55, y, f"K {listing.price:,.2f}")

    y -= 20
    p.setFont("Helvetica", 9)
    p.setFillColor(colors.darkgray)
    p.drawString(55, y, f"Availability: {listing.get_stock_status_display()} | Delivery: {listing.get_delivery_option_display()}")

    # Total Box
    y -= 45
    p.setStrokeColor(colors.lightgrey)
    p.line(45, y + 18, width - 45, y + 18)
    p.setFillColorRGB(0.09, 0.53, 0.33)
    p.setFont("Helvetica-Bold", 13)
    p.drawRightString(width - 55, y - 5, f"TOTAL QUOTE: K {listing.price:,.2f}")

    # Notes Footer
    y -= 55
    p.setFillColor(colors.black)
    p.setFont("Helvetica-Bold", 10)
    p.drawString(45, y, "Terms & Ordering Instructions:")
    p.setFont("Helvetica", 9)
    p.drawString(45, y - 16, "1. Confirm stock availability via WhatsApp or phone before making payment.")
    p.drawString(45, y - 30, "2. Delivery fees outside Lusaka Central may vary depending on courier destination.")
    p.drawString(45, y - 44, "3. Generated online via NervianMarket (nervianmarket.up.railway.app).")

    p.showPage()
    p.save()
    buffer.seek(0)
    return FileResponse(buffer, as_attachment=True, filename=f"NervianMarket_Quote_{listing.pk}.pdf")
@login_required
def customer_requests_list(request):
    if not request.user.is_staff:
        return HttpResponseForbidden("Only authorized store administrators can view customer requests.")

    requests_qs = ProductRequest.objects.all().order_by("is_resolved", "-created_at")
    enriched_requests = []
    for req in requests_qs:
        digits = "".join(ch for ch in req.customer_whatsapp if ch.isdigit())
        if digits.startswith("0") and len(digits) == 10:
            digits = "260" + digits[1:]
        elif len(digits) == 9:
            digits = "260" + digits

        reply_msg = quote(
            f"Hello! Regarding your product request on NervianMarket for '{req.item_name}', we can help you source it. Let's confirm the details!"
        )
        wa_link = ("https://wa.me" + f"/{digits}?text={reply_msg}") if digits else ""
        enriched_requests.append({
            "obj": req,
            "wa_link": wa_link,
        })

    pending_count = ProductRequest.objects.filter(is_resolved=False).count()
    return render(
        request,
        "customer_requests.html",
        {
            "requests_list": enriched_requests,
            "pending_count": pending_count,
        },
    )


@login_required
@require_POST
def toggle_customer_request(request, pk):
    if not request.user.is_staff:
        return HttpResponseForbidden("Unauthorized")
    req_obj = get_object_or_404(ProductRequest, pk=pk)
    req_obj.is_resolved = not req_obj.is_resolved
    req_obj.save(update_fields=["is_resolved"])
    status_label = "Resolved" if req_obj.is_resolved else "Pending"
    messages.success(request, f"Request for '{req_obj.item_name}' marked as {status_label}.")
    return redirect("customer_requests_list")


@login_required
@require_POST
def delete_customer_request(request, pk):
    if not request.user.is_staff:
        return HttpResponseForbidden("Unauthorized")
    req_obj = get_object_or_404(ProductRequest, pk=pk)
    req_obj.delete()
    messages.success(request, "Customer request deleted.")
    return redirect("customer_requests_list")
@require_POST
def place_customer_order(request, pk):
    listing = get_object_or_404(ProductListing, pk=pk, status="approved")

    customer_name = request.POST.get("customer_name", "").strip()
    customer_whatsapp = request.POST.get("customer_whatsapp", "").strip()
    delivery_city = request.POST.get("delivery_city", "Lusaka").strip()
    delivery_address = request.POST.get("delivery_address", "").strip()
    payment_method = request.POST.get("payment_method", "airtel_money").strip()
    payment_type = request.POST.get("payment_type", "full").strip()
    transaction_reference = request.POST.get("transaction_reference", "").strip()
    payment_proof = request.FILES.get("payment_proof")

    try:
        quantity = max(1, int(request.POST.get("quantity", 1)))
    except ValueError:
        quantity = 1

    raw_amount = request.POST.get("amount_paid_zmw", "").strip()
    try:
        amount_paid = Decimal(raw_amount) if raw_amount else (listing.price * quantity)
    except InvalidOperation:
        amount_paid = listing.price * quantity

    if not customer_name or not customer_whatsapp:
        messages.error(request, "Please enter your full name and WhatsApp number to place the order.")
        return redirect("listing_detail", pk=pk)

    if payment_method != "cod_lusaka" and not transaction_reference and not payment_proof:
        messages.error(request, "Please enter your Mobile Money/Bank Transaction ID or upload a payment screenshot.")
        return redirect("listing_detail", pk=pk)

    order = CustomerOrder.objects.create(
        listing=listing,
        customer_name=customer_name,
        customer_whatsapp=customer_whatsapp,
        delivery_city=delivery_city,
        delivery_address=delivery_address,
        quantity=quantity,
        payment_method=payment_method,
        payment_type=payment_type,
        amount_paid_zmw=amount_paid,
        transaction_reference=transaction_reference,
        payment_proof=payment_proof,
    )

    messages.success(
        request,
        f"Order {order.order_code} submitted! We are verifying your {order.get_payment_method_display()} payment and will message you on WhatsApp ({customer_whatsapp}) shortly."
    )
    return redirect("listing_detail", pk=pk)

@login_required
def customer_orders_list(request):
    if not request.user.is_staff:
        return HttpResponseForbidden("Only authorized store administrators can manage orders.")

    orders_qs = CustomerOrder.objects.select_related("listing").all()
    enriched_orders = []
    for o in orders_qs:
        digits = "".join(ch for ch in o.customer_whatsapp if ch.isdigit())
        if digits.startswith("0") and len(digits) == 10:
            digits = "260" + digits[1:]
        elif len(digits) == 9:
            digits = "260" + digits

        wa_msg = quote(
            f"Hello {o.customer_name}, we received your NervianMarket order {o.order_code} for '{o.listing.title}' (K {o.amount_paid_zmw:,.2f} via {o.get_payment_method_display()}). Status: {o.get_status_display()}."
        )
        wa_link = ("https://wa.me" + f"/{digits}?text={wa_msg}") if digits else ""
        enriched_orders.append({"obj": o, "wa_link": wa_link})

    pending_orders_count = CustomerOrder.objects.filter(status="pending").count()
    return render(
        request,
        "customer_orders.html",
        {
            "orders_list": enriched_orders,
            "pending_orders_count": pending_orders_count,
        },
    )

@login_required
@require_POST
def update_order_status(request, pk):
    if not request.user.is_staff:
        return HttpResponseForbidden("Unauthorized")
    order = get_object_or_404(CustomerOrder, pk=pk)
    new_status = request.POST.get("status", "")
    if new_status in dict(CustomerOrder.ORDER_STATUS_CHOICES):
        order.status = new_status
        order.save(update_fields=["status"])
        messages.success(request, f"Order {order.order_code} updated to {order.get_status_display()}.")
    return redirect("customer_orders_list")

