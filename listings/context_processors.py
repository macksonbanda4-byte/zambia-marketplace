from .models import SellerUser

def store_contact_context(request):
    admin_user = SellerUser.objects.filter(is_staff=True).order_by("id").first()
    wa_number = admin_user.clean_whatsapp if admin_user else ""
    return {
        "store_whatsapp": wa_number,
    }
