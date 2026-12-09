from django.contrib import admin
from .models import Product, Category, Manufacturer, Tag, Order

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'seller', 'category', 'manufacturer', 'status', 'created_at')
    list_filter = ('status', 'category', 'manufacturer')
    search_fields = ('name', 'description')
    actions = ['make_published', 'make_pending']

    @admin.action(description='Опубликовать выбранные товары')
    def make_published(self, request, queryset):
        updated = queryset.update(status='published')
        self.message_user(request, f'Успешно опубликовано {updated} товаров.')

    @admin.action(description='Отправить на модерацию (скрыть)')
    def make_pending(self, request, queryset):
        updated = queryset.update(status='pending')
        self.message_user(request, f'Отправлено на модерацию {updated} товаров.')

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}

@admin.register(Manufacturer)
class ManufacturerAdmin(admin.ModelAdmin):
    list_display = ('name', 'country')
    search_fields = ('name',)

@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'total_price', 'created_at')
    list_filter = ('created_at', 'user')
    search_fields = ('user__username',)
    readonly_fields = ('created_at', 'user', 'total_price', 'items')
