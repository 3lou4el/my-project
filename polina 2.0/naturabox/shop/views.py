from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import transaction
from .models import Category, Product, Order, OrderItem


def _cart_count(request):
    cart = request.session.get('cart', {})
    return sum(cart.values())


def index(request):
    categories = Category.objects.all()
    gift_boxes = Product.objects.filter(is_gift_box=True)[:4]
    featured_products = Product.objects.filter(is_gift_box=False)[:4]

    return render(request, 'index.html', {
        'categories': categories,
        'gift_boxes': gift_boxes,
        'featured_products': featured_products,
        'cart_count': _cart_count(request),
    })


def catalog(request):
    categories = Category.objects.all()
    products = Product.objects.all()

    category_slug = request.GET.get('category')
    skin_type = request.GET.get('skin_type')
    only_boxes = request.GET.get('boxes')
    query = request.GET.get('q', '').strip()
    sort = request.GET.get('sort', '')

    active_category_obj = None
    if category_slug:
        active_category_obj = Category.objects.filter(slug=category_slug).first()
        products = products.filter(category__slug=category_slug)
    if skin_type:
        products = products.filter(skin_type=skin_type)
    if only_boxes == '1':
        products = products.filter(is_gift_box=True)
    if query:
        products = products.filter(name__icontains=query)

    if sort == 'price_asc':
        products = products.order_by('price')
    elif sort == 'price_desc':
        products = products.order_by('-price')

    return render(request, 'catalog.html', {
        'categories': categories,
        'products': products,
        'skin_types': Product.SKIN_TYPES,
        'active_category': category_slug,
        'active_category_obj': active_category_obj,
        'active_skin': skin_type,
        'only_boxes': only_boxes,
        'query': query,
        'active_sort': sort,
        'cart_count': _cart_count(request),
    })


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)
    related_products = Product.objects.filter(category=product.category).exclude(pk=product.pk)[:4]

    return render(request, 'product_detail.html', {
        'product': product,
        'related_products': related_products,
        'cart_count': _cart_count(request),
    })


def cart_add(request, pk):
    product = get_object_or_404(Product, pk=pk)
    cart = request.session.get('cart', {})
    str_pk = str(pk)
    current_qty = cart.get(str_pk, 0)

    if current_qty + 1 > product.stock:
        messages.warning(request, f'На складе осталось только {product.stock} шт. товара «{product.name}».')
    else:
        cart[str_pk] = current_qty + 1
        request.session['cart'] = cart
        messages.success(request, f'«{product.name}» добавлен в корзину.')

    return redirect(request.META.get('HTTP_REFERER', 'catalog'))


def cart_decrease(request, pk):
    cart = request.session.get('cart', {})
    str_pk = str(pk)

    if str_pk in cart:
        if cart[str_pk] > 1:
            cart[str_pk] -= 1
        else:
            del cart[str_pk]
        request.session['cart'] = cart

    return redirect('cart')


def cart_remove(request, pk):
    cart = request.session.get('cart', {})
    str_pk = str(pk)
    if str_pk in cart:
        del cart[str_pk]
        request.session['cart'] = cart
    return redirect('cart')


def cart_view(request):
    cart = request.session.get('cart', {})
    items = []
    total_price = 0

    for str_pk, qty in cart.items():
        product = Product.objects.filter(pk=int(str_pk)).first()
        if product:
            subtotal = product.price * qty
            total_price += subtotal
            items.append({
                'product': product,
                'quantity': qty,
                'subtotal': subtotal,
            })

    return render(request, 'cart.html', {
        'items': items,
        'total_price': total_price,
        'cart_count': _cart_count(request),
    })


def checkout(request):
    cart = request.session.get('cart', {})
    if not cart:
        messages.warning(request, 'Корзина пуста.')
        return redirect('catalog')

    if request.method == 'POST':
        customer_name = request.POST.get('customer_name', '').strip()
        phone = request.POST.get('phone', '').strip()
        address = request.POST.get('address', '').strip()

        if not (customer_name and phone and address):
            messages.error(request, 'Заполните все поля для оформления заказа.')
            return redirect('cart')

        with transaction.atomic():
            order = Order.objects.create(
                user=request.user if request.user.is_authenticated else None,
                customer_name=customer_name,
                phone=phone,
                address=address,
            )
            total_price = 0

            for str_pk, qty in cart.items():
                product = Product.objects.select_for_update().get(pk=int(str_pk))
                if product.stock < qty:
                    messages.error(request, f'Недостаточно товара «{product.name}» на складе.')
                    transaction.set_rollback(True)
                    return redirect('cart')

                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=qty,
                    price=product.price,
                )
                product.stock -= qty
                product.save()
                total_price += product.price * qty

            order.total_price = total_price
            order.save()

        request.session['cart'] = {}
        return render(request, 'order_success.html', {'order': order, 'cart_count': 0})

    return redirect('cart')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('profile')

    next_url = request.GET.get('next') or request.POST.get('next') or ''

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            messages.success(request, f'Добро пожаловать, {user.first_name or user.username}!')
            return redirect(next_url or 'profile')
        else:
            messages.error(request, 'Неверный логин или пароль.')

    return render(request, 'login.html', {
        'next': next_url,
        'cart_count': _cart_count(request),
    })


def register_view(request):
    if request.user.is_authenticated:
        return redirect('profile')

    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password1 = request.POST.get('password1', '')
        password2 = request.POST.get('password2', '')

        form_data = {'first_name': first_name, 'username': username, 'email': email}

        if len(password1) < 6:
            messages.error(request, 'Пароль должен содержать минимум 6 символов.')
            return render(request, 'register.html', {'form_data': form_data, 'cart_count': _cart_count(request)})

        if password1 != password2:
            messages.error(request, 'Пароли не совпадают.')
            return render(request, 'register.html', {'form_data': form_data, 'cart_count': _cart_count(request)})

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Пользователь с таким логином уже существует.')
            return render(request, 'register.html', {'form_data': form_data, 'cart_count': _cart_count(request)})

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password1,
            first_name=first_name,
        )
        login(request, user)
        messages.success(request, 'Аккаунт успешно создан!')
        return redirect('profile')

    return render(request, 'register.html', {'cart_count': _cart_count(request)})


def logout_view(request):
    logout(request)
    messages.info(request, 'Вы вышли из аккаунта.')
    return redirect('index')


@login_required(login_url='login')
def profile_view(request):
    orders = Order.objects.filter(user=request.user).prefetch_related('items__product')
    return render(request, 'profile.html', {
        'orders': orders,
        'cart_count': _cart_count(request),
    })