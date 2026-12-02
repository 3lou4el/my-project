import os
import textwrap
from io import BytesIO
from decimal import Decimal

import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.core.files.base import ContentFile
from PIL import Image, ImageDraw, ImageFont
from shop.models import Category, Product


def load_font(size, serif=False):
    font_candidates = (
        ['georgia.ttf', 'georgiab.ttf', 'times.ttf', 'DejaVuSerif.ttf']
        if serif
        else ['segoeui.ttf', 'arial.ttf', 'DejaVuSans.ttf']
    )
    for name in font_candidates:
        for path in [name, os.path.join(r'C:\Windows\Fonts', name), f'/usr/share/fonts/truetype/dejavu/{name}']:
            if os.path.exists(path):
                try:
                    return ImageFont.truetype(path, size)
                except OSError:
                    pass
    return ImageFont.load_default()


def generate_product_image(title, subtitle, bg_hex, accent_hex, is_box=False):
    width, height = 800, 600
    img = Image.new('RGB', (width, height), bg_hex)
    draw = ImageDraw.Draw(img)

    # Декоративные мягкие фигуры на фоне
    draw.ellipse((520, -80, 920, 320), fill=accent_hex)
    draw.ellipse((-120, 360, 260, 740), fill=accent_hex)

    # Центральная карточка-подложка (имитация флакона или крафт-бокса)
    if is_box:
        # Силуэт подарочного бокса с лентой
        box_rect = (250, 110, 550, 345)
        draw.rounded_rectangle(box_rect, radius=22, fill='#FAF8F5', outline='#2C3E35', width=3)
        # Крышка и лента
        draw.rectangle((250, 155, 550, 165), fill='#2C3E35')
        draw.rectangle((392, 110, 408, 345), fill='#C47A5A')
        draw.ellipse((355, 76, 402, 116), outline='#C47A5A', width=5)
        draw.ellipse((398, 76, 445, 116), outline='#C47A5A', width=5)
    else:
        # Силуэт эко-флакона
        draw.rounded_rectangle((368, 78, 432, 128), radius=8, fill='#2C3E35')
        draw.rectangle((382, 128, 418, 152), fill='#C47A5A')
        draw.rounded_rectangle((312, 148, 488, 355), radius=28, fill='#FAF8F5', outline='#2C3E35', width=3)
        draw.rectangle((334, 198, 466, 308), fill=bg_hex, outline='#E6DFD5', width=2)

    # Шрифты
    font_brand = load_font(18, serif=False)
    font_title = load_font(30, serif=True)
    font_sub = load_font(18, serif=False)

    # Лого на этикетке/боксе
    brand_text = 'NATURABOX'
    b_box = draw.textbbox((0, 0), brand_text, font=font_brand)
    b_w = b_box[2] - b_box[0]
    label_y = 240 if not is_box else 218
    if is_box:
        draw.rounded_rectangle((310, 206, 490, 252), radius=10, fill='#FAF8F5', outline='#E6DFD5', width=2)
    draw.text(((width - b_w) / 2, label_y), brand_text, fill='#2C3E35', font=font_brand)

    # Название товара внизу
    wrapped = textwrap.wrap(title, width=32)[:2]
    y_text = 395
    for line in wrapped:
        t_box = draw.textbbox((0, 0), line, font=font_title)
        t_w = t_box[2] - t_box[0]
        draw.text(((width - t_w) / 2, y_text), line, fill='#2C3E35', font=font_title)
        y_text += 38

    # Подпись (объем / категория)
    s_box = draw.textbbox((0, 0), subtitle, font=font_sub)
    s_w = s_box[2] - s_box[0]
    draw.text(((width - s_w) / 2, y_text + 10), subtitle, fill='#6E7671', font=font_sub)

    buffer = BytesIO()
    img.save(buffer, format='PNG')
    return ContentFile(buffer.getvalue())


CATEGORIES = [
    ('Подарочные боксы', 'gift-boxes'),
    ('Сыворотки и масла', 'serums'),
    ('Кремы для лица', 'creams'),
    ('Очищение и тоники', 'cleansing'),
    ('Уход за телом', 'body-care'),
]

PRODUCTS = [
    # Подарочные боксы (4 шт.)
    {
        'category': 'gift-boxes',
        'name': 'Бокс «Утреннее сияние»',
        'skin_type': 'all',
        'volume': '3 средства в крафт-боксе',
        'is_gift_box': True,
        'price': Decimal('3890.00'),
        'stock': 12,
        'description': (
            'Готовый набор для свежести и ровного тона кожи.\n'
            'Внутри: пенка с ромашкой (150 мл), витаминная сыворотка с ниацинамидом (30 мл) '
            'и легкий флюид с экстрактом зеленого чая (50 мл). Упакован в крафт-коробку с льняной лентой.'
        ),
        'bg': '#EFE6DC',
        'accent': '#E4D4C3',
    },
    {
        'category': 'gift-boxes',
        'name': 'Бокс «Глубокое увлажнение»',
        'skin_type': 'dry',
        'volume': '4 средства + открытка',
        'is_gift_box': True,
        'price': Decimal('4590.00'),
        'stock': 8,
        'description': (
            'Интенсивная программа восстановления для сухой и обезвоженной кожи.\n'
            'В составе бокса: гидролат розы, гиалуроновая сыворотка, питательный крем с церамидами '
            'и бальзам для губ с маслом ши.'
        ),
        'bg': '#EAE4DC',
        'accent': '#DBD2C6',
    },
    {
        'category': 'gift-boxes',
        'name': 'Бокс «Домашний SPA-вечер»',
        'skin_type': 'sensitive',
        'volume': '3 средства для тела',
        'is_gift_box': True,
        'price': Decimal('3290.00'),
        'stock': 15,
        'description': (
            'Атмосферный подарочный набор для расслабления после долгого дня.\n'
            'Внутри: сахарный скраб с лавандой, сухое масло миндаля и баттер для тела с экстрактом овса.'
        ),
        'bg': '#E6ECE8',
        'accent': '#D5E0D9',
    },
    {
        'category': 'gift-boxes',
        'name': 'Бокс «Чистый баланс»',
        'skin_type': 'combo',
        'volume': '3 средства в эко-коробке',
        'is_gift_box': True,
        'price': Decimal('3650.00'),
        'stock': 10,
        'description': (
            'Сбалансированный уход для комбинированной и склонной к жирности кожи.\n'
            'Содержит мягкий гель с цинком, матирующий тоник с розмарином и сыворотку с центеллой.'
        ),
        'bg': '#EDE8DF',
        'accent': '#DFD6C7',
    },

    # Сыворотки и масла (2 шт.)
    {
        'category': 'serums',
        'name': 'Сыворотка с гиалуроном и алоэ',
        'skin_type': 'dry',
        'volume': '30 мл',
        'is_gift_box': False,
        'price': Decimal('1690.00'),
        'stock': 22,
        'description': (
            'Концентрированная увлажняющая сыворотка с разномолекулярной гиалуроновой кислотой '
            'и соком алоэ вера. Мгновенно убирает чувство стянутости и возвращает коже упругость.'
        ),
        'bg': '#E7EFEA',
        'accent': '#D6E4DC',
    },
    {
        'category': 'serums',
        'name': 'Сыворотка с ниацинамидом 10%',
        'skin_type': 'oily',
        'volume': '30 мл',
        'is_gift_box': False,
        'price': Decimal('1790.00'),
        'stock': 18,
        'description': (
            'Выравнивает тон, сужает поры и контролирует жирный блеск в течение дня.\n'
            'Обогащена цинком и экстрактом центеллы азиатской для бережного успокоения кожи.'
        ),
        'bg': '#EFEAE2',
        'accent': '#E2D9CB',
    },

    # Кремы для лица (2 шт.)
    {
        'category': 'creams',
        'name': 'Крем-флюид с церамидами и овсом',
        'skin_type': 'sensitive',
        'volume': '50 мл',
        'is_gift_box': False,
        'price': Decimal('1950.00'),
        'stock': 14,
        'description': (
            'Нежный защитный крем без эфирных масел и отдушек. Укрепляет липидный барьер, '
            'снимает покраснения и подходит даже для самой реактивной кожи.'
        ),
        'bg': '#F3ECE4',
        'accent': '#E7DACD',
    },
    {
        'category': 'creams',
        'name': 'Ночной питательный крем «Сквалан»',
        'skin_type': 'dry',
        'volume': '50 мл',
        'is_gift_box': False,
        'price': Decimal('2150.00'),
        'stock': 9,
        'description': (
            'Бархатистая формула на основе оливкового сквалана, масла жожоба и витамина Е. '
            'За ночь восстанавливает кожу, делая её мягкой и отдохнувшей к утру.'
        ),
        'bg': '#EAE3DA',
        'accent': '#DCD2C5',
    },

    # Очищение и тоники (2 шт.)
    {
        'category': 'cleansing',
        'name': 'Энзимная пенка с зеленым чаем',
        'skin_type': 'combo',
        'volume': '150 мл',
        'is_gift_box': False,
        'price': Decimal('1190.00'),
        'stock': 25,
        'description': (
            'Воздушная пенка на мягких растительных ПАВах бережно очищает поры, '
            'не пересушивая кожу. Подходит для ежедневного утреннего и вечернего умывания.'
        ),
        'bg': '#E6EDE7',
        'accent': '#D5E1D7',
    },
    {
        'category': 'cleansing',
        'name': 'Органический гидролат дамасской розы',
        'skin_type': 'all',
        'volume': '100 мл',
        'is_gift_box': False,
        'price': Decimal('980.00'),
        'stock': 30,
        'description': (
            '100% натуральная цветочная вода паровой дистилляции. Тонизирует, освежает в течение дня '
            'и подготавливает кожу к нанесению сывороток и кремов.'
        ),
        'bg': '#F3E8E4',
        'accent': '#E7D5CE',
    },

    # Уход за телом (2 шт.)
    {
        'category': 'body-care',
        'name': 'Скраб для тела «Инжир и миндаль»',
        'skin_type': 'all',
        'volume': '250 г',
        'is_gift_box': False,
        'price': Decimal('1350.00'),
        'stock': 16,
        'description': (
            'Деликатный тростниковый скраб с маслом сладкого миндаля и экстрактом инжира. '
            'Мягко обновляет кожу и оставляет легкий теплый шлейф без ощущения липкости.'
        ),
        'bg': '#EFE5DC',
        'accent': '#E2D2C4',
    },
    {
        'category': 'body-care',
        'name': 'Крем-баттер для тела «Ши и вербена»',
        'skin_type': 'dry',
        'volume': '200 мл',
        'is_gift_box': False,
        'price': Decimal('1490.00'),
        'stock': 20,
        'description': (
            'Взбитое масло ши, кокоса и экстракт лимонной вербены. Тает от тепла рук, '
            'быстро впитывается и глубоко питает сухие участки кожи.'
        ),
        'bg': '#EBE8DF',
        'accent': '#DDD8CA',
    },
]


def run():
    print('Начинаем наполнение базы NaturaBox...')

    cat_map = {}
    for name, slug in CATEGORIES:
        cat, created = Category.objects.get_or_create(slug=slug, defaults={'name': name})
        if not created and cat.name != name:
            cat.name = name
            cat.save()
        cat_map[slug] = cat
        print(f'Категория: {cat.name} ({"создана" if created else "уже есть"})')

    for idx, item in enumerate(PRODUCTS, start=1):
        product, created = Product.objects.update_or_create(
            name=item['name'],
            defaults={
                'category': cat_map[item['category']],
                'skin_type': item['skin_type'],
                'volume': item['volume'],
                'is_gift_box': item['is_gift_box'],
                'description': item['description'],
                'price': item['price'],
                'stock': item['stock'],
            },
        )

        # Генерируем и сохраняем обложку
        img_file = generate_product_image(
            title=item['name'],
            subtitle=item['volume'],
            bg_hex=item['bg'],
            accent_hex=item['accent'],
            is_box=item['is_gift_box'],
        )
        filename = f'naturabox_{idx:02d}.png'
        product.image.save(filename, img_file, save=True)
        print(f'Товар [{idx:02d}]: {product.name} — ок')

    print('Готово! База NaturaBox заполнена.')


if __name__ == '__main__':
    run()