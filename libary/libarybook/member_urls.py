from django.urls import path
from . import member_views

urlpatterns = [
    # หน้ารายการหนังสือและค้นหา
    path('books/', member_views.book_list, name='member_book_list'),
    path('books/<int:book_id>/', member_views.book_detail, name='book_detail'),
    path('books/<int:book_id>/borrow/', member_views.borrow_book, name='borrow_book'),
    
    # การยืม-คืนของสมาชิก
    path('my-loans/', member_views.my_loans, name='my_loans'),
    path('my-loans/<int:loan_id>/extend/', member_views.extend_loan, name='extend_loan'),
    path('my-loans/<int:loan_id>/return/', member_views.return_book, name='return_book'),
    
    # จองหนังสือ (สำหรับครู/อาจารย์)
    path('books/<int:book_id>/reserve/', member_views.reserve_book, name='reserve_book'),
    path('my-reservations/', member_views.my_reservations, name='my_reservations'),
    
    # โปรไฟล์สมาชิก
    path('profile/', member_views.profile, name='member_profile'),
    path('profile/edit/', member_views.edit_profile, name='edit_profile'),
]