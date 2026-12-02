import os
from pathlib import Path
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from shop.models import Part

MAPPING = {
    'LUK-3148675': 'lukoil_5w40',
    'MOB-154285': 'mobil_5w30',
    'MANN-W9142': 'mann_w9142',
    'FIL-AP1392': 'filtron_ap1392',
    'BOS-1987432': 'bosch_cabin_filter',
    'BREM-P85075': 'brembo_pads',
    'TRW-GDB1550': 'trw_pads',
    'NGK-BKR6E11': 'ngk_bkr6e11',
    'BOS-0242236': 'bosch_iridium',
    'KYB-334834': 'kyb_excelg',
    'LEM-3536701': 'lemforder_link',
    'BOS-3397007': 'bosch_aerotwin',
}

parts_dir = Path('media/parts')
exts = ('.jpg', '.jpeg', '.png', '.webp')

attached = 0
for sku, stem in MAPPING.items():
    found = next((parts_dir / f'{stem}{ext}' for ext in exts if (parts_dir / f'{stem}{ext}').exists()), None)
    if found:
        updated = Part.objects.filter(sku=sku).update(image=f'parts/{found.name}')
        if updated:
            attached += 1
            print(f'[OK] {sku} -> {found.name}')
    else:
        print(f'[НЕТ ФАЙЛА] {stem}.*')

print(f'\nПривязано фото: {attached} из {len(MAPPING)}')