from django.db import models
from django.contrib.auth.models import User


class Category(models.Model):
    name = models.CharField('Название категории', max_length=100)
    slug = models.SlugField('URL-метка', unique=True)

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'

    def __str__(self):
        return self.name


class Product(models.Model):
    SKIN_TYPES = [
        ('all', 'Для всех типов кожи'),
        ('dry', 'Сухая'),
        ('oily', 'Жирная'),
        ('combo', 'Комбинированная'),
        ('sensitive', 'Чувствительная'),
    ]

    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name='products', verbose_name='Категория'
    )
    name = models.CharField('Название товара или набора', max_length=200)
    skin_type = models.CharField('Тип кожи', max_length=20, choices=SKIN_TYPES, default='all')
    volume = models.CharField('Объем / Состав набора', max_length=100, help_text='Например: 100 мл или 3 средства в боксе')
    is_gift_box = models.BooleanField('Подарочный бокс', default=False)
    description = models.TextField('Описание и натуральный состав', blank=True)
    price = models.DecimalField('Цена (₽)', max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField('Остаток на складе', default=15)
    image = models.ImageField('Фото товара', upload_to='products/', blank=True, null=True)
    created_at = models.DateTimeField('Дата добавления', auto_now_add=True)

    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} ({self.volume})'


class Order(models.Model):
    STATUS_CHOICES = [
        ('new', 'Новый'),
        ('packing', 'Собирается бокс'),
        ('shipped', 'Передан в доставку'),
        ('completed', 'Выполнен'),
        ('canceled', 'Отменен'),
    ]

    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='orders', verbose_name='Покупатель'
    )
    customer_name = models.CharField('ФИО получателя', max_length=150)
    phone = models.CharField('Телефон', max_length=30)
    address = models.TextField('Адрес доставки')
    total_price = models.DecimalField('Итоговая сумма', max_digits=10, decimal_places=2, default=0)
    status = models.CharField('Статус', max_length=20, choices=STATUS_CHOICES, default='new')
    created_at = models.DateTimeField('Дата заказа', auto_now_add=True)

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'
        ordering = ['-created_at']

    def __str__(self):
        return f'Заказ №{self.id} — {self.customer_name}'


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name='Товар')
    quantity = models.PositiveIntegerField('Количество', default=1)
    price = models.DecimalField('Цена на момент заказа', max_digits=10, decimal_places=2)

    def __str__(self):
        return f'{self.product.name} × {self.quantity}'