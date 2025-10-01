from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm, PasswordChangeForm
from django.contrib import messages
from django.db.models import Q
from .models import Book, Category, Member, Borrowing
from .forms import BookForm, CategoryForm, MemberForm, BorrowingForm, UserRegisterForm
from .decorators import librarian_required, active_member_required as member_required
from datetime import datetime, timedelta

# Home page
def home(request):
    context = {}
    if request.user.is_authenticated:
        if request.user.is_staff:
            # สถิติสำหรับเจ้าหน้าที่
            context.update({
                'total_books': Book.objects.count(),
                'total_members': Member.objects.filter(is_active=True).count(),
                'active_loans': Borrowing.objects.filter(status='borrowed').count(),
                'overdue_loans': Borrowing.objects.filter(status='borrowed', due_date__lt=datetime.now().date()).count()
            })
        else:
            # ข้อมูลสำหรับสมาชิก
            try:
                member = request.user.member_profile
                context.update({
                    'active_loans': Borrowing.objects.filter(member=member, status='borrowed'),
                    'loan_history': Borrowing.objects.filter(member=member, status='returned').order_by('-return_date')[:5]
                })
            except Member.DoesNotExist:
                pass
    return render(request, 'libarybook/home.html', context)

# User Authentication Views
def register_view(r):
    if r.method == 'POST':
        form = UserRegisterForm(r.POST)
        if form.is_valid():
            user = form.save()  # This will create both User and Member profile
            login(r, user)
            messages.success(r, 'สมัครสมาชิกสำเร็จ!')
            # Redirect to home page instead of dashboard for regular users
            return redirect('home')
    else:
        form = UserRegisterForm()
    return render(r, 'libarybook/register.html', {'form': form})

def login_view(r):
    if r.method == 'POST':
        username = r.POST['username']
        password = r.POST['password']
        user = authenticate(r, username=username, password=password)
        if user:
            login(r, user)
            messages.success(r, f'ยินดีต้อนรับ {user.username}!')
            return redirect('dashboard')
        else:
            messages.error(r, 'ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง')
    return render(r, 'libarybook/login.html')

@login_required
def logout_view(r):
    logout(r)
    messages.info(r, 'ออกจากระบบสำเร็จ')
    return redirect('home')

@login_required
def reset_password(r):
    if r.method == 'POST':
        form = PasswordChangeForm(r.user, r.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(r, user)
            messages.success(r, 'เปลี่ยนรหัสผ่านสำเร็จ!')
            return redirect('dashboard')
    else:
        form = PasswordChangeForm(r.user)
    return render(r, 'libarybook/reset_password.html', {'form': form})

# Dashboard
@login_required
def dashboard(r):
    books = Book.objects.all()[:5]
    categories = Category.objects.filter(is_active=True)
    total_books = Book.objects.count()
    total_members = Member.objects.count()
    active_borrowings = Borrowing.objects.filter(status='borrowed').count()
    
    ctx = {
        'books': books,
        'categories': categories,
        'total_books': total_books,
        'total_members': total_members,
        'active_borrowings': active_borrowings,
    }
    return render(r, 'libarybook/dashboard.html', ctx)

# Book CRUD
@login_required
@librarian_required
def book_list(r):
    q = r.GET.get('q', '')
    books = Book.objects.all()
    if q:
        books = books.filter(Q(title__icontains=q) | Q(author__icontains=q) | Q(isbn__icontains=q))
    return render(r, 'libarybook/book_list.html', {'books': books, 'query': q})

@login_required
@librarian_required
def book_create(r):
    if r.method == 'POST':
        form = BookForm(r.POST)
        if form.is_valid():
            form.save()
            messages.success(r, 'เพิ่มหนังสือสำเร็จ!')
            return redirect('staff_book_list')
    else:
        form = BookForm()
    return render(r, 'libarybook/book_form.html', {'form': form, 'title': 'เพิ่มหนังสือ'})

@login_required
@librarian_required
def book_update(r, pk):
    book = get_object_or_404(Book, pk=pk)
    if r.method == 'POST':
        form = BookForm(r.POST, instance=book)
        if form.is_valid():
            form.save()
            messages.success(r, 'แก้ไขหนังสือสำเร็จ!')
            return redirect('staff_book_list')
    else:
        form = BookForm(instance=book)
    return render(r, 'libarybook/book_form.html', {'form': form, 'title': 'แก้ไขหนังสือ'})

@login_required
@librarian_required
def book_delete(r, pk):
    book = get_object_or_404(Book, pk=pk)
    if r.method == 'POST':
        book.delete()
        messages.success(r, 'ลบหนังสือสำเร็จ!')
        return redirect('staff_book_list')
    return render(r, 'libarybook/book_confirm_delete.html', {'book': book})

# Category CRUD
@login_required
@librarian_required
def category_list(r):
    categories = Category.objects.all()
    return render(r, 'libarybook/category_list.html', {'categories': categories})

@login_required
@librarian_required
def category_create(r):
    if r.method == 'POST':
        form = CategoryForm(r.POST)
        if form.is_valid():
            form.save()
            messages.success(r, 'เพิ่มหมวดหมู่สำเร็จ!')
            return redirect('category_list')
    else:
        form = CategoryForm()
    return render(r, 'libarybook/category_form.html', {'form': form, 'title': 'เพิ่มหมวดหมู่'})

@login_required
@librarian_required
def category_update(r, pk):
    category = get_object_or_404(Category, pk=pk)
    if r.method == 'POST':
        form = CategoryForm(r.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(r, 'แก้ไขหมวดหมู่สำเร็จ!')
            return redirect('category_list')
    else:
        form = CategoryForm(instance=category)
    return render(r, 'libarybook/category_form.html', {'form': form, 'title': 'แก้ไขหมวดหมู่'})

@login_required
@librarian_required
def category_delete(r, pk):
    category = get_object_or_404(Category, pk=pk)
    if r.method == 'POST':
        category.delete()
        messages.success(r, 'ลบหมวดหมู่สำเร็จ!')
        return redirect('category_list')
    return render(r, 'libarybook/category_confirm_delete.html', {'category': category})

# Borrowing Management
@login_required
@librarian_required
def borrowing_list(request):
    """รายการยืมทั้งหมด (สำหรับเจ้าหน้าที่)"""
    borrowings = Borrowing.objects.all().select_related('member', 'book')
    return render(request, 'libarybook/borrowing_list.html', {'borrowings': borrowings})

@login_required
@librarian_required
def borrowing_create(request):
    """สร้างรายการยืมใหม่ (สำหรับเจ้าหน้าที่)"""
    if request.method == 'POST':
        form = BorrowingForm(request.POST)
        if form.is_valid():
            borrowing = form.save()
            messages.success(request, f'สร้างรายการยืมสำเร็จ กำหนดคืน {borrowing.due_date:%d/%m/%Y}')
            return redirect('borrowing_list')
    else:
        form = BorrowingForm()
    
    return render(request, 'libarybook/borrowing_form.html', {
        'form': form,
        'title': 'สร้างรายการยืม'
    })

@login_required
@librarian_required
def borrowing_return(request, pk):
    """รับคืนหนังสือ (สำหรับเจ้าหน้าที่)"""
    borrowing = get_object_or_404(Borrowing, pk=pk)
    
    if borrowing.status != 'borrowed':
        messages.error(request, 'หนังสือเล่มนี้ถูกคืนไปแล้ว')
        return redirect('borrowing_list')
    
    if request.method == 'POST':
        borrowing.return_date = datetime.now().date()
        borrowing.status = 'returned'
        
        # คำนวณค่าปรับ (ถ้ามี)
        if borrowing.due_date < borrowing.return_date:
            days_late = (borrowing.return_date - borrowing.due_date).days
            fine_per_day = 5  # ค่าปรับต่อวัน
            borrowing.fine_amount = days_late * fine_per_day
        
        borrowing.save()
        
        # อัพเดตจำนวนหนังสือ
        book = borrowing.book
        book.quantity += 1
        book.save()
        
        messages.success(request, f'รับคืนหนังสือ "{book.title}" เรียบร้อยแล้ว')
        if borrowing.fine_amount > 0:
            messages.warning(request, f'มีค่าปรับ {borrowing.fine_amount} บาท')
        
        return redirect('borrowing_list')
    
    return render(request, 'libarybook/borrowing_return.html', {
        'borrowing': borrowing
    })
