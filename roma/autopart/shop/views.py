from decimal import Decimal
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.db import transaction
from django.db.models import Avg, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Category, Order, OrderItem, Part, Review


def index(request):
    categories = Category.objects.all()
    featured_parts = Part.objects.filter(is_available=True, stock__gt=0)[:6]
    return render(request, 'shop/index.html', {
        'categories': categories,
        'featured_parts': featured_parts,
    })


def catalog(request):
    parts = Part.objects.select_related('category').all()
    categories = Category.objects.all()
    brands = Part.objects.values_list('brand', flat=True).distinct().order_by('brand')

    q = request.GET.get('q', '').strip()
    cat_slug = request.GET.get('category', '').strip()
    brand = request.GET.get('brand', '').strip()
    in_stock = request.GET.get('in_stock')
    sort = request.GET.get('sort', 'new')

    if q:
        parts = parts.filter(
            Q(sku__icontains=q)
            | Q(name__icontains=q)
            | Q(brand__icontains=q)
            | Q(car_model__icontains=q)
        )
    if cat_slug:
        parts = parts.filter(category__slug=cat_slug)
    if brand:
        parts = parts.filter(brand=brand)
    if in_stock == '1':
        parts = parts.filter(is_available=True, stock__gt=0)

    if sort == 'price_asc':
        parts = parts.order_by('price')
    elif sort == 'price_desc':
        parts = parts.order_by('-price')
    else:
        parts = parts.order_by('-created_at')

    return render(request, 'shop/catalog.html', {
        'parts': parts,
        'categories': categories,
        'brands': brands,
        'q': q,
        'current_category': cat_slug,
        'current_brand': brand,
        'in_stock': in_stock,
        'sort': sort,
    })


def part_detail(request, pk):
    part = get_object_or_404(Part.objects.select_related('category'), pk=pk)
    reviews = part.reviews.select_related('user').all()
    avg_rating = reviews.aggregate(avg=Avg('rating'))['avg']

    if request.method == 'POST':
        if not request.user.is_authenticated:
            messages.warning(request, 'Войдите в аккаунт, чтобы оставить отзыв.')
            return redirect('shop:login')

        rating = int(request.POST.get('rating', 5))
        text = request.POST.get('text', '').strip()
        if text and 1 <= rating <= 5:
            Review.objects.create(part=part, user=request.user, rating=rating, text=text)
            messages.success(request, 'Отзыв опубликован.')
            return redirect('shop:part_detail', pk=part.pk)
        messages.error(request, 'Заполните текст отзыва.')

    return render(request, 'shop/part_detail.html', {
        'part': part,
        'reviews': reviews,
        'avg_rating': avg_rating,
    })


def _get_cart_items(request):
    cart = request.session.get('cart', {})
    items = []
    total = Decimal('0.00')
    part_ids = [int(pid) for pid in cart.keys()]
    parts_map = {p.id: p for p in Part.objects.filter(id__in=part_ids)}

    for pid_str, qty in list(cart.items()):
        part = parts_map.get(int(pid_str))
        if not part:
            cart.pop(pid_str, None)
            continue
        subtotal = part.price * qty
        total += subtotal
        items.append({
            'part': part,
            'quantity': qty,
            'subtotal': subtotal,
        })

    request.session['cart'] = cart
    return items, total


def cart_view(request):
    items, total = _get_cart_items(request)
    return render(request, 'shop/cart.html', {
        'items': items,
        'total': total,
    })


@require_POST
def cart_add(request, pk):
    part = get_object_or_404(Part, pk=pk)
    if not part.is_available or part.stock <= 0:
        messages.error(request, 'Товара нет в наличии.')
        return redirect(request.META.get('HTTP_REFERER', 'shop:catalog'))

    cart = request.session.get('cart', {})
    pid = str(part.id)
    qty = int(request.POST.get('quantity', 1))
    new_qty = cart.get(pid, 0) + max(1, qty)

    if new_qty > part.stock:
        new_qty = part.stock
        messages.warning(request, f'На складе доступно только {part.stock} шт.')
    else:
        messages.success(request, f'«{part.name}» добавлен в корзину.')

    cart[pid] = new_qty
    request.session['cart'] = cart
    request.session.modified = True
    return redirect(request.META.get('HTTP_REFERER', 'shop:catalog'))


@require_POST
def cart_update(request, pk):
    part = get_object_or_404(Part, pk=pk)
    cart = request.session.get('cart', {})
    pid = str(part.id)
    qty = int(request.POST.get('quantity', 1))

    if qty <= 0:
        cart.pop(pid, None)
    elif qty > part.stock:
        cart[pid] = part.stock
        messages.warning(request, f'Максимум на складе: {part.stock} шт.')
    else:
        cart[pid] = qty

    request.session['cart'] = cart
    request.session.modified = True
    return redirect('shop:cart')


@require_POST
def cart_remove(request, pk):
    cart = request.session.get('cart', {})
    cart.pop(str(pk), None)
    request.session['cart'] = cart
    request.session.modified = True
    messages.info(request, 'Позиция удалена из корзины.')
    return redirect('shop:cart')


@login_required
def checkout(request):
    items, total = _get_cart_items(request)
    if not items:
        messages.warning(request, 'Корзина пуста.')
        return redirect('shop:catalog')

    if request.method == 'POST':
        phone = request.POST.get('phone', '').strip()
        delivery_type = request.POST.get('delivery_type', 'pickup')
        address = request.POST.get('address', '').strip()
        comment = request.POST.get('comment', '').strip()

        if not phone:
            messages.error(request, 'Укажите контактный телефон.')
            return render(request, 'shop/checkout.html', {'items': items, 'total': total})

        if delivery_type == 'delivery' and not address:
            messages.error(request, 'Для доставки укажите адрес.')
            return render(request, 'shop/checkout.html', {'items': items, 'total': total})

        with transaction.atomic():
            for item in items:
                part = Part.objects.select_for_update().get(pk=item['part'].pk)
                if item['quantity'] > part.stock:
                    messages.error(request, f'Недостаточно «{part.name}» на складе (осталось {part.stock} шт.).')
                    return redirect('shop:cart')

            order = Order.objects.create(
                user=request.user,
                phone=phone,
                delivery_type=delivery_type,
                address=address if delivery_type == 'delivery' else 'Самовывоз из пункта выдачи AutoPart',
                comment=comment,
                total_price=total,
            )

            for item in items:
                part = Part.objects.select_for_update().get(pk=item['part'].pk)
                OrderItem.objects.create(
                    order=order,
                    part=part,
                    quantity=item['quantity'],
                    price_at_order=part.price,
                )
                part.stock -= item['quantity']
                if part.stock == 0:
                    part.is_available = False
                part.save(update_fields=['stock', 'is_available'])

        request.session['cart'] = {}
        request.session.modified = True
        messages.success(request, f'Заказ №{order.id} успешно оформлен!')
        return redirect('shop:profile')

    return render(request, 'shop/checkout.html', {
        'items': items,
        'total': total,
    })


@login_required
def profile_view(request):
    orders = (
        Order.objects.filter(user=request.user)
        .prefetch_related('items__part')
        .order_by('-created_at')
    )
    return render(request, 'shop/profile.html', {'orders': orders})


@login_required
@require_POST
def cancel_order(request, pk):
    order = get_object_or_404(Order, pk=pk, user=request.user)
    if order.status != 'new':
        messages.error(request, 'Отменить можно только новый заказ.')
        return redirect('shop:profile')

    with transaction.atomic():
        for item in order.items.select_related('part').all():
            part = item.part
            part.stock += item.quantity
            part.is_available = True
            part.save(update_fields=['stock', 'is_available'])
        order.status = 'cancelled'
        order.save(update_fields=['status'])

    messages.info(request, f'Заказ №{order.id} отменён, товары возвращены на склад.')
    return redirect('shop:profile')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('shop:profile')

    form = UserCreationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, 'Аккаунт создан! Добро пожаловать в AutoPart.')
        return redirect('shop:index')
    return render(request, 'shop/auth.html', {'form': form, 'mode': 'register'})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('shop:profile')

    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        return redirect(request.GET.get('next') or 'shop:profile')
    return render(request, 'shop/auth.html', {'form': form, 'mode': 'login'})


def logout_view(request):
    logout(request)
    return redirect('shop:index')