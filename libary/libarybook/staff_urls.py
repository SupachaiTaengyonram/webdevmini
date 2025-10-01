from django.urls import path
from . import staff_views

urlpatterns = [
    # หน้าแดชบอร์ด
    path('', staff_views.dashboard, name='staff_dashboard'),

    # จัดการหนังสือ
    path('books/', staff_views.book_list, name='staff_book_list'),
    path('books/create/', staff_views.book_create, name='staff_book_create'),
    path('books/<int:book_id>/edit/', staff_views.book_update, name='staff_book_update'),
    path('books/<int:book_id>/delete/', staff_views.book_delete, name='staff_book_delete'),
    path('books/<int:book_id>/borrow/', staff_views.borrow_book, name='staff_book_borrow'),
    
    # จัดการหมวดหมู่
    path('categories/', staff_views.category_list, name='staff_category_list'),
    path('categories/create/', staff_views.category_create, name='staff_category_create'),
    path('categories/<int:pk>/edit/', staff_views.category_update, name='staff_category_update'),
    path('categories/<int:pk>/delete/', staff_views.category_delete, name='staff_category_delete'),
    
    # จัดการสมาชิก
    path('members/', staff_views.member_list, name='staff_member_list'),
    path('members/<int:member_id>/', staff_views.member_detail, name='staff_member_detail'),
    path('members/<int:member_id>/edit/', staff_views.edit_member, name='staff_edit_member'),
    path('members/<int:member_id>/toggle-status/', staff_views.toggle_member_status, name='staff_member_toggle_status'),
    
    # จัดการการยืม-คืน
    path('loans/', staff_views.loan_list, name='staff_loan_list'),
    path('loans/<int:loan_id>/return/', staff_views.return_book, name='staff_return_book'),
    path('loans/<int:loan_id>/extend/', staff_views.extend_loan, name='staff_extend_loan'),
]