from django.contrib import admin
from django.urls import path, include
from libarybook import views, member_views, staff_views

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Home & Auth
    path('', views.home, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('reset-password/', views.reset_password, name='reset_password'),
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # Books for Members
    path('books/', member_views.book_list, name='book_list'),
    path('books/<int:book_id>/', member_views.book_detail, name='book_detail'),
    
    # Member URLs
    path('member/', include('libarybook.member_urls')),
    
    # Staff URLs
    path('staff/', include('libarybook.staff_urls')),
]