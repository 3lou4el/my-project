from django.db import models
from django.contrib.auth.models import User


class Category(models.Model):
    name = models.CharField('Название категории', max_length=100)
    slug = models.SlugField('URL-идентификатор', max_length=100, unique=True)
    description = models.TextField('Описание', blank=True)

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'
        ordering = ['name']

    def __str__(self):
        return self.name


class Part(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='parts',
        verbose_name='Категория',
    )
    sku = models.CharField('Артикул (SKU)', max_length=50, unique=True)
    name = models.CharField('Наименование', max_length=200)
    brand = models.CharField('Производитель', max_length=100)
    car_model = models.CharField('Совместимость (марка/модель)', max_length=200)
    description = models.TextField('Описание и характеристики', blank=True)
    price = models.DecimalField('Цена, ₽', max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField('Остаток на складе', default=0)
    is_available = models.BooleanField('Доступен к заказу', default=True)
    image = models.ImageField('Фотография', upload_to='parts/', blank=True, null=True)
    created_at = models.DateTimeField('Дата добавления', auto_now_add=True)

    class Meta:
        verbose_name = 'Запчасть'
        verbose_name_plural = 'Запчасти'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.brand} {self.name} ({self.sku})'


class Order(models.Model):
    DELIVERY_CHOICES = [
        ('pickup', 'Самовывоз из магазина'),
        ('delivery', 'Доставка курьером'),
    ]

    STATUS_CHOICES = [
        ('new', 'Новый'),
        ('processing', 'В сборке'),
        ('ready', 'Готов к выдаче'),
        ('completed', 'Выдан'),
        ('cancelled', 'Отменён'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='orders',
        verbose_name='Покупатель',
    )
    phone = models.CharField('Телефон', max_length=20, blank=True)
    delivery_type = models.CharField(
        'Способ получения',
        max_length=20,
        choices=DELIVERY_CHOICES,
        default='pickup',
    )
    address = models.CharField('Адрес доставки', max_length=255, blank=True)
    status = models.CharField(
        'Статус заказа',
        max_length=20,
        choices=STATUS_CHOICES,
        default='new',
    )
    total_price = models.DecimalField('Итоговая сумма, ₽', max_digits=10, decimal_places=2, default=0)
    comment = models.TextField('Комментарий к заказу', blank=True)
    created_at = models.DateTimeField('Дата оформления', auto_now_add=True)

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'
        ordering = ['-created_at']

    def __str__(self):
        return f'Заказ №{self.id} ({self.user.username})'

    def recalculate_total(self):
        total = sum(item.get_cost() for item in self.items.all())
        self.total_price = total
        self.save(update_fields=['total_price'])


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='Заказ',
    )
    part = models.ForeignKey(
        Part,
        on_delete=models.PROTECT,
        related_name='order_items',
        verbose_name='Запчасть',
    )
    quantity = models.PositiveIntegerField('Количество', default=1)
    price_at_order = models.DecimalField('Цена на момент заказа, ₽', max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = 'Позиция заказа'
        verbose_name_plural = 'Позиции заказа'

    def __str__(self):
        return f'{self.part.name} × {self.quantity}'

    def get_cost(self):
        return self.quantity * self.price_at_order


class Review(models.Model):
    RATING_CHOICES = [(i, f'{i} ★') for i in range(1, 6)]

    part = models.ForeignKey(
        Part,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name='Запчасть',
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name='Автор',
    )
    rating = models.PositiveSmallIntegerField('Оценка', choices=RATING_CHOICES, default=5)
    text = models.TextField('Текст отзыва')
    created_at = models.DateTimeField('Дата публикации', auto_now_add=True)

    class Meta:
        verbose_name = 'Отзыв'
        verbose_name_plural = 'Отзывы'
        ordering = ['-created_at']

    def __str__(self):
        return f'Отзыв {self.user.username} на {self.part.sku} ({self.rating}/5)'