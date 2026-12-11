from .models import Cart


def cart_summary(request):
    if not request.user.is_authenticated:
        return {"cart_item_count": 0}

    cart, _ = Cart.objects.get_or_create(user=request.user)
    return {"cart_item_count": cart.total_items}
