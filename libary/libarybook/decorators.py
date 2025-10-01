from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test, login_required
from django.core.exceptions import PermissionDenied
from functools import wraps
from .models import Borrowing, Member

from django.shortcuts import redirect

def librarian_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not (request.user.is_staff or request.user.is_superuser):
            messages.error(request, 'คุณไม่มีสิทธิ์เข้าถึงส่วนนี้ กรุณาเข้าสู่ระบบด้วยบัญชีเจ้าหน้าที่')
            return redirect('home')
        return view_func(request, *args, **kwargs)
    return _wrapped_view

def active_member_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        try:
            member = request.user.member_profile
            if not member.is_membership_valid():
                messages.error(request, 'สมาชิกภาพของคุณหมดอายุหรือถูกระงับ')
                return redirect('home')
            return view_func(request, *args, **kwargs)
        except Member.DoesNotExist:
            messages.error(request, 'คุณต้องเป็นสมาชิกเพื่อใช้งานส่วนนี้')
            return redirect('home')
    return _wrapped_view

def can_borrow(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        try:
            member = request.user.member_profile
            current_loans = Borrowing.objects.filter(
                member=member,
                status='borrowed'
            ).count()
            if current_loans >= member.get_max_books():
                messages.error(request, f'คุณไม่สามารถยืมหนังสือเพิ่มได้ (สูงสุด {member.get_max_books()} เล่ม)')
                return redirect('my_loans')
            return view_func(request, *args, **kwargs)
        except Member.DoesNotExist:
            messages.error(request, 'คุณต้องเป็นสมาชิกเพื่อยืมหนังสือ')
            return redirect('home')
    return _wrapped_view

def can_reserve(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        try:
            member = request.user.member_profile
            if not member.can_reserve():
                messages.error(request, 'คุณไม่มีสิทธิ์จองหนังสือล่วงหน้า')
                raise PermissionDenied
            return view_func(request, *args, **kwargs)
        except Member.DoesNotExist:
            messages.error(request, 'คุณต้องเป็นสมาชิกเพื่อจองหนังสือ')
            raise PermissionDenied
    return _wrapped_view