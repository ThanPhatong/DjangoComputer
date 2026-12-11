from decimal import Decimal
from django.contrib import messages
from django.db import transaction
from django.db.models import Prefetch, Q
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Category, Product, ProductImage, Customer, Order, OrderItem


def _cart_data(request):
    cart = request.session.get("cart", {})
    items, total, count = [], Decimal("0.00"), 0
    for product_id, quantity in cart.items():
        if not str(product_id).isdigit():
            continue
        product = Product.objects.filter(pk=int(product_id)).select_related("brand").first()
        if not product:
            continue
        quantity = max(1, int(quantity))
        line_total = product.price * quantity
        items.append({"product": product, "quantity": quantity, "line_total": line_total})
        total += line_total
        count += quantity
    return items, total, count


def _images_for(product):
    images = list(product.productimage_set.all())
    if images:
        return images
    others = Product.objects.filter(name=product.name).exclude(pk=product.pk).prefetch_related(
        Prefetch("productimage_set", queryset=ProductImage.objects.order_by("id"))
    )
    for other in others:
        images = list(other.productimage_set.all())
        if images:
            return images
    return []


def _common(request, context=None):
    _, _, cart_count = _cart_data(request)
    data = {"cart_count": cart_count}
    if context:
        data.update(context)
    return data


def product_list(request):
    categories = Category.objects.order_by("name")
    products = Product.objects.select_related("brand", "category").prefetch_related(
        Prefetch("productimage_set", queryset=ProductImage.objects.order_by("id"))
    )
    selected = None
    category_id = request.GET.get("category", "")
    if category_id.isdigit():
        selected = categories.filter(pk=int(category_id)).first()
        if selected:
            products = products.filter(category=selected)
    query = request.GET.get("q", "").strip()
    if query:
        products = products.filter(Q(name__icontains=query) | Q(brand__name__icontains=query) |
                                   Q(category__name__icontains=query) | Q(description__icontains=query))
    sort = request.GET.get("sort", "")
    if sort == "price_low":
        products = products.order_by("price", "name")
    elif sort == "price_high":
        products = products.order_by("-price", "name")
    elif sort == "name":
        products = products.order_by("name")
    else:
        products = products.order_by("name", "pk")

    items = []
    for product in products:
        images = list(product.productimage_set.all()) or _images_for(product)
        items.append({"product": product, "cover": images[0] if images else None,
                      "photo_count": len(images)})
    return render(request, "ComputerApp/product_list.html", _common(request, {
        "items": items, "categories": categories, "selected": selected,
        "total": len(items), "query": query, "sort": sort,
    }))


def product_detail(request, pk):
    product = get_object_or_404(Product.objects.select_related("brand", "category"), pk=pk)
    images = _images_for(product)
    related = []
    for item in Product.objects.filter(category=product.category).exclude(pk=pk).select_related(
        "brand"
    ).prefetch_related(Prefetch("productimage_set", queryset=ProductImage.objects.order_by("id")))[:4]:
        photos = list(item.productimage_set.all()) or _images_for(item)
        related.append({"product": item, "cover": photos[0] if photos else None})
    return render(request, "ComputerApp/product_detail.html", _common(request, {
        "product": product, "images": images, "related": related,
    }))


@require_POST
def add_to_cart(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if product.stock < 1:
        messages.error(request, "Sorry, this product is currently out of stock.")
        return redirect("product_detail", pk=pk)
    try:
        quantity = max(1, min(20, int(request.POST.get("quantity", "1"))))
    except (TypeError, ValueError):
        quantity = 1
    cart = request.session.get("cart", {})
    key = str(product.pk)
    cart[key] = min(product.stock, int(cart.get(key, 0)) + quantity)
    request.session["cart"] = cart
    messages.success(request, f"{product.name} was added to your cart.")
    return redirect("cart")


def cart_view(request):
    items, total, count = _cart_data(request)
    return render(request, "ComputerApp/cart.html", _common(request, {
        "items": items, "total": total, "count": count,
    }))


@require_POST
def update_cart(request, pk):
    cart = request.session.get("cart", {})
    product = get_object_or_404(Product, pk=pk)
    try:
        quantity = int(request.POST.get("quantity", "1"))
    except (TypeError, ValueError):
        quantity = 1
    if quantity <= 0:
        cart.pop(str(pk), None)
    elif product.stock > 0:
        cart[str(pk)] = min(quantity, product.stock)
    else:
        cart.pop(str(pk), None)
    request.session["cart"] = cart
    return redirect("cart")


@require_POST
def remove_from_cart(request, pk):
    cart = request.session.get("cart", {})
    cart.pop(str(pk), None)
    request.session["cart"] = cart
    messages.info(request, "Item removed from your cart.")
    return redirect("cart")


def checkout(request):
    items, total, count = _cart_data(request)
    if not items:
        messages.info(request, "Your cart is empty. Add a product before checkout.")
        return redirect("product_list")
    error = ""
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        email = request.POST.get("email", "").strip()
        phone = request.POST.get("phone", "").strip()
        address = request.POST.get("address", "").strip()
        if not all([name, email, phone, address]):
            error = "Please complete every field."
        else:
            try:
                with transaction.atomic():
                    locked_items = []
                    fresh_total = Decimal("0.00")
                    for row in items:
                        product = Product.objects.select_for_update().get(pk=row["product"].pk)
                        qty = row["quantity"]
                        if product.stock < qty:
                            raise ValueError(f"Only {product.stock} left for {product.name}.")
                        locked_items.append((product, qty))
                        fresh_total += product.price * qty
                    customer = Customer.objects.create(name=name, email=email, phone=phone, address=address)
                    order = Order.objects.create(customer=customer, total_amount=fresh_total, status="Pending")
                    for product, qty in locked_items:
                        OrderItem.objects.create(order=order, product=product, quantity=qty, price=product.price)
                        product.stock -= qty
                        product.save(update_fields=["stock"])
                request.session["cart"] = {}
                request.session["last_order_id"] = order.pk
                return redirect("order_success", pk=order.pk)
            except ValueError as exc:
                error = str(exc)
            except Product.DoesNotExist:
                error = "A product in your cart is no longer available. Please review your cart."
        items, total, count = _cart_data(request)
    return render(request, "ComputerApp/checkout.html", _common(request, {
        "items": items, "total": total, "count": count, "error": error,
    }))


def order_success(request, pk):
    order = get_object_or_404(Order.objects.select_related("customer").prefetch_related("orderitem_set__product"), pk=pk)
    return render(request, "ComputerApp/order_success.html", _common(request, {"order": order}))
