from django.contrib import admin
from .models import Book, Category, Member, Borrowing, Reservation

@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'isbn', 'category', 'quantity', 'is_available')
    list_filter = ('category', 'is_available')
    search_fields = ('title', 'author', 'isbn')
    list_per_page = 20

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name',)

@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ('user', 'member_type', 'phone', 'registration_date', 'expiration_date', 'member_status', 'is_active')
    list_filter = ('member_type', 'member_status', 'is_active')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'phone')
    date_hierarchy = 'registration_date'

@admin.register(Borrowing)
class BorrowingAdmin(admin.ModelAdmin):
    list_display = ('member', 'book', 'borrow_date', 'due_date', 'return_date', 'status', 'fine_amount')
    list_filter = ('status', 'extended')
    search_fields = ('member__user__username', 'book__title')
    date_hierarchy = 'borrow_date'

@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ('member', 'book', 'reservation_date', 'expiration_date', 'status')
    list_filter = ('status',)
    search_fields = ('member__user__username', 'book__title')
    date_hierarchy = 'reservation_date'
