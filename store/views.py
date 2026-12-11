from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import CheckoutForm, LoginForm, RegistrationForm
from .models import Cart, CartItem, Category, Order, OrderItem, Product


def _get_cart(user):
    cart, _ = Cart.objects.get_or_create(user=user)
    return cart


def home(request):
    featured_products = Product.objects.select_related("category").filter(stock__gt=0)[:8]
    categories = Category.objects.prefetch_related("products")
    return render(
        request,
        "home.html",
        {"featured_products": featured_products, "categories": categories},
    )


def product_list(request):
    products = Product.objects.select_related("category")
    categories = Category.objects.all()
    query = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "").strip()
    min_price = request.GET.get("min_price", "").strip()
    max_price = request.GET.get("max_price", "").strip()

    if query:
        products = products.filter(Q(name__icontains=query) | Q(description__icontains=query))

    if category_id:
        products = products.filter(category_id=category_id)

    for field_name, value, lookup in [
        ("min_price", min_price, "price__gte"),
        ("max_price", max_price, "price__lte"),
    ]:
        if value:
            try:
                products = products.filter(**{lookup: Decimal(value)})
            except (InvalidOperation, ValueError):
                messages.warning(request, f"Ignored invalid {field_name.replace('_', ' ')}.")

    return render(
        request,
        "product_list.html",
        {
            "products": products,
            "categories": categories,
            "query": query,
            "selected_category": category_id,
            "min_price": min_price,
            "max_price": max_price,
        },
    )


def product_detail(request, pk):
    product = get_object_or_404(Product.objects.select_related("category"), pk=pk)
    related_products = (
        Product.objects.select_related("category")
        .filter(category=product.category)
        .exclude(pk=product.pk)[:4]
    )
    return render(request, "product_detail.html", {"product": product, "related_products": related_products})


def register_view(request):
    if request.user.is_authenticated:
        return redirect("profile")

    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        Cart.objects.create(user=user)
        login(request, user)
        messages.success(request, "Welcome to ShopEase. Your account is ready.")
        return redirect("home")

    return render(request, "register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("profile")

    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        messages.success(request, "You are signed in.")
        next_url = request.GET.get("next") or "profile"
        return redirect(next_url)

    return render(request, "login.html", {"form": form})


def logout_view(request):
    logout(request)
    messages.info(request, "You have been signed out.")
    return redirect("home")


@login_required
@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    if product.stock < 1:
        messages.error(request, "This product is currently out of stock.")
        return redirect(product)

    cart = _get_cart(request.user)
    cart_item, created = CartItem.objects.get_or_create(cart=cart, product=product)
    try:
        requested_quantity = int(request.POST.get("quantity", 1) or 1)
    except (TypeError, ValueError):
        requested_quantity = 1
    requested_quantity = max(requested_quantity, 1)
    new_quantity = requested_quantity if created else cart_item.quantity + requested_quantity
    cart_item.quantity = min(new_quantity, product.stock)
    cart_item.save()

    if new_quantity > product.stock:
        messages.warning(request, "Quantity adjusted to available stock.")
    else:
        messages.success(request, f"{product.name} added to your cart.")
    return redirect("cart")


@login_required
def cart_view(request):
    cart = _get_cart(request.user)
    items = cart.items.select_related("product")
    return render(request, "cart.html", {"cart": cart, "items": items})


@login_required
@require_POST
def update_cart(request, item_id):
    cart_item = get_object_or_404(CartItem.objects.select_related("product", "cart"), pk=item_id, cart__user=request.user)
    try:
        quantity = int(request.POST.get("quantity", 1))
    except ValueError:
        quantity = 1

    if quantity <= 0:
        cart_item.delete()
        messages.info(request, "Item removed from your cart.")
    else:
        cart_item.quantity = min(quantity, cart_item.product.stock)
        cart_item.save()
        messages.success(request, "Cart updated.")
    return redirect("cart")


@login_required
@require_POST
def remove_from_cart(request, item_id):
    cart_item = get_object_or_404(CartItem, pk=item_id, cart__user=request.user)
    cart_item.delete()
    messages.info(request, "Item removed from your cart.")
    return redirect("cart")


@login_required
def checkout(request):
    cart = _get_cart(request.user)
    items = list(cart.items.select_related("product"))
    if not items:
        messages.warning(request, "Your cart is empty.")
        return redirect("product_list")

    initial = {
        "full_name": request.user.get_full_name(),
        "email": request.user.email,
    }
    form = CheckoutForm(request.POST or None, initial=initial)

    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            for item in items:
                product = Product.objects.select_for_update().get(pk=item.product.pk)
                if item.quantity > product.stock:
                    messages.error(request, f"Only {product.stock} units of {product.name} are available.")
                    return redirect("cart")

            order = Order.objects.create(
                user=request.user,
                total_amount=cart.total_price,
                **form.cleaned_data,
            )
            for item in items:
                product = Product.objects.select_for_update().get(pk=item.product.pk)
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=item.quantity,
                    price=product.price,
                )
                product.stock -= item.quantity
                product.save(update_fields=["stock"])

            cart.items.all().delete()

        messages.success(request, "Your order has been placed.")
        return redirect("order_success", order_id=order.pk)

    return render(request, "checkout.html", {"form": form, "cart": cart, "items": items})


@login_required
def order_success(request, order_id):
    order = get_object_or_404(Order.objects.prefetch_related("items__product"), pk=order_id, user=request.user)
    return render(request, "order_success.html", {"order": order})


@login_required
def profile(request):
    orders = request.user.orders.prefetch_related("items__product")
    total_spent = orders.aggregate(total=Sum("total_amount"))["total"] or Decimal("0.00")
    return render(request, "profile.html", {"orders": orders, "total_spent": total_spent})
