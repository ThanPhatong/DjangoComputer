from django.contrib import admin
from .models import Category, Brand, Product, ProductImage, Customer, Order, OrderItem


class ProductImageInline(admin.TabularInline):
    """Upload any number of photos directly on the product's admin page."""
    model = ProductImage
    extra = 3


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "brand", "price", "stock")
    list_display_links = ("name",)      # click the name to open the full edit page
    list_editable = ("category", "brand", "price", "stock")  # edit these right in the list
    list_filter = ("category", "brand")
    search_fields = ("name", "description")
    list_per_page = 50
    inlines = [ProductImageInline]


admin.site.register(Category)
admin.site.register(Brand)
admin.site.register(ProductImage)
admin.site.register(Customer)
admin.site.register(Order)
admin.site.register(OrderItem)
