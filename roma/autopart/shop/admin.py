from django.contrib import admin
from .models import Category, Part, Order, OrderItem, Review


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)


@admin.register(Part)
class PartAdmin(admin.ModelAdmin):
    list_display = ('sku', 'brand', 'name', 'category', 'price', 'stock', 'is_available')
    list_filter = ('category', 'brand', 'is_available')
    search_fields = ('sku', 'name', 'brand', 'car_model')
    list_editable = ('price', 'stock', 'is_available')


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'phone', 'delivery_type', 'status', 'total_price', 'created_at')
    list_filter = ('status', 'delivery_type', 'created_at')
    search_fields = ('id', 'user__username', 'phone', 'address')
    list_editable = ('status',)
    inlines = [OrderItemInline]


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('part', 'user', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('part__sku', 'part__name', 'user__username', 'text')


admin.site.site_header = 'AutoPart — Панель управления'
admin.site.site_title = 'AutoPart Admin'
admin.site.index_title = 'Управление магазином автозапчастей'