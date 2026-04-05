from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Address, User, WishlistItem


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + ((
        'Profile',
        {'fields': ('phone', 'avatar')},
    ),)
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff')


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'city', 'state', 'is_default')
    list_filter = ('address_type', 'country', 'is_default')
    search_fields = ('title', 'user__username', 'full_name', 'city', 'state')


@admin.register(WishlistItem)
class WishlistItemAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'created_at')
    search_fields = ('user__username', 'product__name')
