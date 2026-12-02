import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth.models import User
from shop.models import Category, Part, Review


def run():
    categories_data = [
        ('Моторные масла', 'motor-oils', 'Синтетические и полусинтетические масла для бензиновых и дизельных ДВС.'),
        ('Фильтры', 'filters', 'Масляные, воздушные, салонные и топливные фильтры.'),
        ('Тормозная система', 'brakes', 'Тормозные колодки, диски и рабочие жидкости.'),
        ('Свечи и зажигание', 'ignition', 'Свечи зажигания, катушки и высоковольтные провода.'),
        ('Подвеска и рулевое', 'suspension', 'Амортизаторы, стойки стабилизатора, шаровые опоры.'),
        ('Автохимия и аксессуары', 'accessories', 'Щётки стеклоочистителя, присадки и средства ухода.'),
    ]

    cats = {}
    for name, slug, desc in categories_data:
        cat, _ = Category.objects.get_or_create(
            slug=slug,
            defaults={'name': name, 'description': desc},
        )
        cats[slug] = cat

    parts_data = [
        ('motor-oils', 'LUK-3148675', 'Genesis Armortech 5W-40 4л', 'LUKOIL', 'Универсальное (LADA, Kia, Hyundai, VW)', 2890, 18,
         'Полностью синтетическое моторное масло стандарта API SN/CF, ACEA A3/B4.'),
        ('motor-oils', 'MOB-154285', 'Mobil 1 ESP 5W-30 4л', 'Mobil', 'VW Polo, Skoda Rapid, Toyota Camry', 5450, 9,
         'Синтетическое масло с пониженной зольностью для современных двигателей с катализаторами.'),
        ('filters', 'MANN-W9142', 'Масляный фильтр W 914/2', 'MANN-FILTER', 'LADA Granta, Vesta, Kalina, Priora', 620, 35,
         'Классический накручиваемый масляный фильтр с обратным клапаном.'),
        ('filters', 'FIL-AP1392', 'Воздушный фильтр AP 139/2', 'Filtron', 'Kia Rio III/IV, Hyundai Solaris', 780, 24,
         'Обеспечивает высокую степень очистки воздуха и стабильный расход топлива.'),
        ('filters', 'BOS-1987432', 'Салонный угольный фильтр', 'Bosch', 'VW Polo Sedan, Skoda Rapid', 950, 15,
         'Многослойный угольный фильтр задерживает пыль, сажу и неприятные запахи.'),
        ('brakes', 'BREM-P85075', 'Тормозные колодки передние', 'Brembo', 'VW Polo, Skoda Rapid, Audi A1', 3650, 12,
         'Низкий уровень шума и стабильное торможение при нагреве.'),
        ('brakes', 'TRW-GDB1550', 'Тормозные колодки задние', 'TRW', 'Kia Rio, Hyundai Solaris, i30', 2490, 10,
         'Комплект из 4 колодок с противоскрипными пластинами.'),
        ('ignition', 'NGK-BKR6E11', 'Свеча зажигания BKR6E-11', 'NGK', 'Kia Rio, Hyundai Solaris, Mitsubishi Lancer', 410, 48,
         'Никелевая свеча зажигания со стабильным искрообразованием.'),
        ('ignition', 'BOS-0242236', 'Свеча зажигания Double Iridium', 'Bosch', 'Toyota Camry, RAV4, Corolla', 1190, 20,
         'Иридиевый центральный электрод с увеличенным ресурсом до 90 000 км.'),
        ('suspension', 'KYB-334834', 'Амортизатор передний Excel-G', 'KYB', 'LADA Vesta, Renault Logan II', 4750, 6,
         'Двухтрубный газомасляный амортизатор, восстанавливает заводскую управляемость.'),
        ('suspension', 'LEM-3536701', 'Стойка стабилизатора передняя', 'Lemförder', 'VW Polo, Skoda Fabia, Rapid', 1680, 14,
         'Усиленный шарнир с пыльником повышенной износостойкости.'),
        ('accessories', 'BOS-3397007', 'Щётки стеклоочистителя Aerotwin (компл.)', 'Bosch', 'LADA Vesta, Kia Rio, Hyundai Solaris', 2150, 16,
         'Бескаркасные щётки 600/400 мм с равномерным прижимом по всей длине.'),
    ]

    created_parts = []
    for cat_slug, sku, name, brand, car, price, stock, desc in parts_data:
        part, _ = Part.objects.get_or_create(
            sku=sku,
            defaults={
                'category': cats[cat_slug],
                'name': name,
                'brand': brand,
                'car_model': car,
                'price': price,
                'stock': stock,
                'is_available': stock > 0,
                'description': desc,
            },
        )
        created_parts.append(part)

    # Тестовый покупатель и пара отзывов
    user, created = User.objects.get_or_create(username='client')
    if created:
        user.set_password('client12345')
        user.first_name = 'Алексей'
        user.save()

    if created_parts and not Review.objects.exists():
        Review.objects.create(
            part=created_parts[0],
            user=user,
            rating=5,
            text='Отличное масло, заливаю уже третью замену подряд. В мороз запускается без проблем.',
        )
        Review.objects.create(
            part=created_parts[2],
            user=user,
            rating=5,
            text='Оригинальный фильтр, встал как родной, клапан держит.',
        )

    print(f'Готово! Категорий: {Category.objects.count()}, запчастей: {Part.objects.count()}.')


if __name__ == '__main__':
    run()