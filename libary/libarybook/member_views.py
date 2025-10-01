from itertools import count
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from datetime import datetime, timedelta
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from .models import Book, Borrowing, Member, Reservation
from .forms import MemberForm
from .decorators import librarian_required, active_member_required, can_borrow, can_reserve

@active_member_required
def book_detail(request, book_id):
    """หน้าแสดงรายละเอียดหนังสือ"""
    book = get_object_or_404(Book, id=book_id)
    member = request.user.member_profile if hasattr(request.user, 'member_profile') else None
    
    return render(request, 'libarybook/book_detail.html', {
        'book': book,
        'member': member
    })

@active_member_required
def book_list(request):
    """หน้ารายการหนังสือสำหรับสมาชิก"""
    query = request.GET.get('q', '')
    category = request.GET.get('category', '')
    
    books = Book.objects.all()
    if query:
        books = books.filter(
            Q(title__icontains=query) |
            Q(author__icontains=query) |
            Q(isbn__icontains=query)
        )
    if category:
        books = books.filter(category_id=category)
    
    return render(request, 'libarybook/book_list.html', {
        'books': books,
        'query': query,
        'selected_category': category
    })

@active_member_required
@can_borrow
def borrow_book(request, book_id):
    """ยืมหนังสือ"""
    book = get_object_or_404(Book, id=book_id)
    member = request.user.member_profile
    
    if not book.is_available:
        messages.error(request, 'หนังสือไม่พร้อมให้ยืม')
        return redirect('book_detail', book_id=book_id)
    
    # สร้างรายการยืม
    loan_days = member.get_loan_days()
    due_date = datetime.now().date() + timedelta(days=loan_days)
    
    Borrowing.objects.create(
        book=book,
        member=member,
        due_date=due_date
    )
    
    book.quantity -= 1
    book.save()
    
    messages.success(request, f'ยืมหนังสือสำเร็จ กำหนดคืน {due_date:%d/%m/%Y}')
    return redirect('my_loans')

@active_member_required
def my_loans(request):
    """ดูประวัติการยืม-คืนของตนเอง"""
    member = request.user.member_profile
    active_loans = Borrowing.objects.filter(
        member=member,
        status='borrowed'
    )
    history = Borrowing.objects.filter(
        member=member,
        status='returned'
    ).order_by('-return_date')[:10]
    
    return render(request, 'libarybook/my_loans.html', {
        'active_loans': active_loans,
        'history': history
    })

@login_required
@active_member_required
def profile(request):
    """แสดงหน้าโปรไฟล์สำหรับสมาชิก"""
    member = request.user.member_profile
    
    # การยืมปัจจุบัน
    active_loans = Borrowing.objects.filter(
        member=member,
        status='borrowed'
    ).select_related('book').order_by('due_date')

    # การจองที่รอดำเนินการ
    pending_reservations = Reservation.objects.filter(
        member=member,
        status='pending'
    ).select_related('book').order_by('expiration_date')

    # ประวัติการยืมทั้งหมด
    loan_history = Borrowing.objects.filter(
        member=member
    ).select_related('book').order_by('-borrow_date')

    # ประวัติการจองทั้งหมด
    reservation_history = Reservation.objects.filter(
        member=member
    ).select_related('book').order_by('-reservation_date')

    context = {
        'member': member,
        'active_loans': active_loans,
        'pending_reservations': pending_reservations,
        'loan_history': loan_history,
        'reservation_history': reservation_history,
    }
    return render(request, 'libarybook/profile.html', context)

@active_member_required
def extend_loan(request, loan_id):
    """ขยายเวลาการยืม"""
    loan = get_object_or_404(Borrowing, id=loan_id)
    member = request.user.member_profile

    # ตรวจสอบว่าเป็นหนังสือที่ตัวเองยืมหรือไม่
    if loan.member != member:
        messages.error(request, 'คุณไม่มีสิทธิ์ขยายเวลาการยืมหนังสือเล่มนี้')
        return redirect('my_loans')

    # ตรวจสอบว่าสามารถขยายเวลาได้หรือไม่
    if loan.status != 'borrowed':
        messages.error(request, 'ไม่สามารถขยายเวลาการยืมได้')
        return redirect('my_loans')
    
    if loan.extended:
        messages.error(request, 'คุณได้ขยายเวลาการยืมหนังสือเล่มนี้ไปแล้ว')
        return redirect('my_loans')
    
    # ขยายเวลาการยืม
    loan.due_date += timedelta(days=loan.member.get_loan_days())
    loan.extended = True
    loan.save()
    
    messages.success(request, f'ขยายเวลาการยืมสำเร็จ กำหนดคืนใหม่: {loan.due_date:%d/%m/%Y}')
    return redirect('my_loans')

@active_member_required
def return_book(request, loan_id):
    """คืนหนังสือ"""
    loan = get_object_or_404(Borrowing, id=loan_id)
    member = request.user.member_profile
    
    # ตรวจสอบว่าเป็นหนังสือที่ตัวเองยืมหรือไม่
    if loan.member != member:
        messages.error(request, 'คุณไม่มีสิทธิ์คืนหนังสือเล่มนี้')
        return redirect('my_loans')
    
    # ตรวจสอบว่าสถานะเป็น 'borrowed' หรือไม่
    if loan.status != 'borrowed':
        messages.error(request, 'หนังสือเล่มนี้ถูกคืนไปแล้ว')
        return redirect('my_loans')
    
    # คืนหนังสือ
    loan.status = 'returned'
    loan.return_date = datetime.now().date()
    
    # คำนวณค่าปรับ (ถ้ามี)
    if loan.due_date < loan.return_date:
        days_overdue = (loan.return_date - loan.due_date).days
        fine_per_day = 5  # ค่าปรับต่อวัน
        loan.fine_amount = days_overdue * fine_per_day
    
    loan.save()
    
    # อัพเดทจำนวนหนังสือ
    book = loan.book
    book.quantity += 1
    if not book.is_available:
        book.is_available = True
    book.save()
    
    # ตรวจสอบว่าสามารถขยายเวลาได้หรือไม่
    if loan.status != 'borrowed':
        messages.error(request, 'ไม่สามารถขยายเวลาการยืมได้ เนื่องจากหนังสือถูกคืนแล้ว')
        return redirect('my_loans')

    if loan.extended:
        messages.error(request, 'คุณได้ขยายเวลาการยืมหนังสือเล่มนี้ไปแล้ว')
        return redirect('my_loans')

    # ขยายเวลาการยืม
    extension_days = member.get_loan_days()  # ขยายเวลาตามประเภทสมาชิก
    loan.due_date = loan.due_date + timedelta(days=extension_days)
    loan.extended = True
    loan.save()

    messages.success(request, f'ขยายเวลาการยืมสำเร็จ กำหนดคืนใหม่: {loan.due_date:%d/%m/%Y}')
    return redirect('my_loans')

@active_member_required
@can_reserve
def reserve_book(request, book_id):
    """จองหนังสือ (สำหรับครู/อาจารย์)"""
    book = get_object_or_404(Book, id=book_id)
    member = request.user.member_profile

    # ตรวจสอบว่าเคยจองหนังสือเล่มนี้ไว้แล้วหรือไม่
    existing_reservation = Reservation.objects.filter(
        member=member,
        book=book,
        status='pending'
    ).first()

    if existing_reservation:
        messages.error(request, 'คุณได้จองหนังสือเล่มนี้ไว้แล้ว')
        return redirect('book_detail', book_id=book_id)

    # ตรวจสอบว่าหนังสือพร้อมให้ยืมหรือไม่
    if book.is_available:
        messages.error(request, 'หนังสือพร้อมให้ยืมแล้ว ไม่จำเป็นต้องจอง')
        return redirect('book_detail', book_id=book_id)

    # สร้างการจอง
    expiration_date = datetime.now().date() + timedelta(days=7)  # การจองมีอายุ 7 วัน
    Reservation.objects.create(
        book=book,
        member=member,
        expiration_date=expiration_date
    )

    messages.success(request, f'จองหนังสือสำเร็จ การจองจะหมดอายุในวันที่ {expiration_date:%d/%m/%Y}')
    return redirect('my_reservations')
    book = get_object_or_404(Book, id=book_id)
    member = request.user.member_profile

    # ตรวจสอบว่าเคยจองหนังสือเล่มนี้ไว้แล้วหรือไม่
    existing_reservation = Reservation.objects.filter(
        member=member,
        book=book,
        status='pending'
    ).first()

    if existing_reservation:
        messages.error(request, 'คุณได้จองหนังสือเล่มนี้ไว้แล้ว')
        return redirect('book_detail', book_id=book_id)

    # ตรวจสอบว่าหนังสือพร้อมให้ยืมหรือไม่
    if book.is_available:
        messages.error(request, 'หนังสือพร้อมให้ยืมแล้ว ไม่จำเป็นต้องจอง')
        return redirect('book_detail', book_id=book_id)

    # สร้างการจอง
    expiration_date = datetime.now().date() + timedelta(days=7)  # การจองมีอายุ 7 วัน
    Reservation.objects.create(
        book=book,
        member=member,
        expiration_date=expiration_date
    )

    messages.success(request, f'จองหนังสือสำเร็จ การจองจะหมดอายุในวันที่ {expiration_date:%d/%m/%Y}')
    return redirect('my_reservations')

@active_member_required
def my_reservations(request):
    """ดูรายการจองของตนเอง"""
    member = request.user.member_profile
    active_reservations = Reservation.objects.filter(
        member=member,
        status='pending'
    ).select_related('book')
    
    past_reservations = Reservation.objects.filter(
        member=member,
        status__in=['fulfilled', 'cancelled', 'expired']
    ).select_related('book').order_by('-reservation_date')[:10]
    
    return render(request, 'libarybook/my_reservations.html', {
        'active_reservations': active_reservations,
        'past_reservations': past_reservations
    })

    """ดูรายการจองของตนเอง"""
    member = request.user.member_profile
    active_reservations = Reservation.objects.filter(
        member=member,
        status='pending'
    ).select_related('book')
    
    past_reservations = Reservation.objects.filter(
        member=member,
        status__in=['fulfilled', 'cancelled', 'expired']
    ).select_related('book').order_by('-reservation_date')[:10]
    
    return render(request, 'libarybook/my_reservations.html', {
        'active_reservations': active_reservations,
        'past_reservations': past_reservations
    })

@active_member_required
def profile(request):
    """ดูข้อมูลส่วนตัว"""
    member = request.user.member_profile
    active_loans = Borrowing.objects.filter(
        member=member,
        status='borrowed'
    ).select_related('book')
    pending_reservations = Reservation.objects.filter(
        member=member,
        status='pending'
    ).select_related('book')
    
    return render(request, 'libarybook/profile.html', {
        'member': member,
        'active_loans': active_loans,
        'pending_reservations': pending_reservations
    })

    """ดูข้อมูลส่วนตัว"""
    member = request.user.member_profile
    active_loans = Borrowing.objects.filter(member=member, status='borrowed')
    pending_reservations = Reservation.objects.filter(member=member, status='pending')
    
    return render(request, 'libarybook/profile.html', {
        'member': member,
        'active_loans': active_loans,
        'pending_reservations': pending_reservations,
    })

@active_member_required
def edit_profile(request):
    """แก้ไขข้อมูลส่วนตัว"""
    member = request.user.member_profile
    
    if request.method == 'POST':
        form = MemberForm(request.POST, instance=member)
        password_form = PasswordChangeForm(request.user, request.POST)
        
        if 'update_profile' in request.POST and form.is_valid():
            form.save()
            messages.success(request, 'อัปเดตข้อมูลส่วนตัวเรียบร้อย')
            return redirect('member_profile')
            
        elif 'change_password' in request.POST and password_form.is_valid():
            user = password_form.save()
            update_session_auth_hash(request, user)  # คงสถานะล็อกอินไว้
            messages.success(request, 'เปลี่ยนรหัสผ่านเรียบร้อย')
            return redirect('member_profile')
    else:
        form = MemberForm(instance=member)
        password_form = PasswordChangeForm(request.user)
    
    return render(request, 'libarybook/edit_profile.html', {
        'form': form,
        'password_form': password_form
    })

    """แก้ไขข้อมูลส่วนตัว"""
    member = request.user.member_profile
    
    if request.method == 'POST':
        form = MemberForm(request.POST, instance=member)
        password_form = PasswordChangeForm(request.user, request.POST)
        
        if 'update_profile' in request.POST and form.is_valid():
            form.save()
            messages.success(request, 'อัปเดตข้อมูลส่วนตัวเรียบร้อย')
            return redirect('member_profile')
            
        elif 'change_password' in request.POST and password_form.is_valid():
            user = password_form.save()
            update_session_auth_hash(request, user)  # คงสถานะล็อกอินไว้
            messages.success(request, 'เปลี่ยนรหัสผ่านเรียบร้อย')
            return redirect('member_profile')
    else:
        form = MemberForm(instance=member)
        password_form = PasswordChangeForm(request.user)
    
    return render(request, 'libarybook/edit_profile.html', {
        'form': form,
        'password_form': password_form
    })

@librarian_required
def admin_book_list(request):
    """จัดการหนังสือ (สำหรับเจ้าหน้าที่)"""
    books = Book.objects.all()
    return render(request, 'libarybook/admin/book_list.html', {'books': books})

@librarian_required
def admin_member_list(request):
    """จัดการสมาชิก (สำหรับเจ้าหน้าที่)"""
    members = Member.objects.all()
    return render(request, 'libarybook/admin/member_list.html', {'members': members})

@librarian_required
def admin_reports(request):
    """รายงานและสถิติ (สำหรับเจ้าหน้าที่)"""
    # สถิติการยืม
    recent_loans = Borrowing.objects.order_by('-borrow_date')[:10]
    
    # หนังสือยอดนิยม
    popular_books = Book.objects.annotate(
        loan_count=count('borrowings')
    ).order_by('-loan_count')[:5]
    
    # สมาชิกที่ยืมบ่อย
    active_members = Member.objects.annotate(
        loan_count=count('borrowings')
    ).order_by('-loan_count')[:5]
    
    return render(request, 'libarybook/admin/reports.html', {
        'recent_loans': recent_loans,
        'popular_books': popular_books,
        'active_members': active_members
    })