from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import Q, Count
from django.utils import timezone
from datetime import datetime, timedelta
from .models import Book, Member, Borrowing, Reservation, Category
from .decorators import librarian_required
from .forms import BookForm, CategoryForm, MemberForm, BorrowingForm

@librarian_required
def book_list(request):
    """จัดการหนังสือ (สำหรับเจ้าหน้าที่)"""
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
        
    categories = Category.objects.filter(is_active=True)
    
    return render(request, 'libarybook/staff/book_list.html', {
        'books': books,
        'categories': categories,
        'query': query,
        'selected_category': category
    })

@librarian_required
def book_create(request):
    """เพิ่มหนังสือใหม่"""
    if request.method == 'POST':
        form = BookForm(request.POST)
        if form.is_valid():
            book = form.save()
            messages.success(request, f'เพิ่มหนังสือ "{book.title}" เรียบร้อยแล้ว')
            return redirect('staff_book_list')
    else:
        form = BookForm()
    
    return render(request, 'libarybook/staff/book_form.html', {
        'form': form,
        'title': 'เพิ่มหนังสือใหม่'
    })

@librarian_required
def book_update(request, book_id):
    """แก้ไขข้อมูลหนังสือ"""
    book = get_object_or_404(Book, id=book_id)
    
    if request.method == 'POST':
        form = BookForm(request.POST, instance=book)
        if form.is_valid():
            book = form.save()
            messages.success(request, f'แก้ไขข้อมูลหนังสือ "{book.title}" เรียบร้อยแล้ว')
            return redirect('staff_book_list')
    else:
        form = BookForm(instance=book)
    
    return render(request, 'libarybook/staff/book_form.html', {
        'form': form,
        'book': book,
        'title': 'แก้ไขข้อมูลหนังสือ'
    })

@librarian_required
def book_delete(request, book_id):
    """ลบหนังสือ"""
    book = get_object_or_404(Book, id=book_id)
    
    if request.method == 'POST':
        title = book.title
        book.delete()
        messages.success(request, f'ลบหนังสือ "{title}" เรียบร้อยแล้ว')
        return redirect('staff_book_list')
    
    return render(request, 'libarybook/staff/book_confirm_delete.html', {
        'book': book
    })

@librarian_required
def category_list(request):
    """แสดงรายการหมวดหมู่ทั้งหมด"""
    categories = Category.objects.all()
    return render(request, 'libarybook/staff/category_list.html', {
        'categories': categories
    })

@librarian_required
def member_detail(request, member_id):
    """แสดงรายละเอียดสมาชิก"""
    member = get_object_or_404(Member, id=member_id)
    active_loans = Borrowing.objects.filter(member=member, status='borrowed')
    loan_history = Borrowing.objects.filter(member=member, status='returned')
    
    return render(request, 'libarybook/staff/member_detail.html', {
        'member': member,
        'active_loans': active_loans,
        'loan_history': loan_history
    })

@librarian_required
def toggle_member_status(request, member_id):
    """เปิด/ปิดการใช้งานบัญชีสมาชิก"""
    if request.method == 'POST':
        member = get_object_or_404(Member, id=member_id)
        member.is_active = not member.is_active
        member.save()
        
        status = 'เปิดใช้งาน' if member.is_active else 'ระงับการใช้งาน'
        messages.success(request, f'ได้{status}บัญชีของ {member.user.get_full_name()} แล้ว')
        
    return redirect('staff_member_list')

@librarian_required
def member_list(request):
    """แสดงรายการสมาชิกทั้งหมด"""
    query = request.GET.get('q', '')
    status = request.GET.get('status', '')
    
    # ดึงข้อมูลสมาชิกพร้อมจำนวนหนังสือที่กำลังยืม
    members = Member.objects.all().annotate(
        active_loans_count=Count('borrowings', filter=Q(borrowings__status='borrowed'))
    )
    
    # ค้นหาสมาชิก
    if query:
        members = members.filter(
            Q(user__username__icontains=query) |
            Q(user__first_name__icontains=query) |
            Q(user__last_name__icontains=query) |
            Q(user__email__icontains=query)
        )
    
    # กรองตามสถานะ
    if status:
        members = members.filter(is_active=(status == 'active'))
    
    return render(request, 'libarybook/staff/member_list.html', {
        'members': members,
        'query': query,
        'selected_status': status
    })

@librarian_required
def category_create(request):
    """เพิ่มหมวดหมู่ใหม่"""
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            category = form.save()
            messages.success(request, f'เพิ่มหมวดหมู่ "{category.name}" เรียบร้อยแล้ว')
            return redirect('staff_category_list')
    else:
        form = CategoryForm()
    
    return render(request, 'libarybook/staff/category_form.html', {
        'form': form,
        'title': 'เพิ่มหมวดหมู่'
    })

@librarian_required
def category_update(request, pk):
    """แก้ไขข้อมูลหมวดหมู่"""
    category = get_object_or_404(Category, pk=pk)
    
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            category = form.save()
            messages.success(request, f'แก้ไขหมวดหมู่ "{category.name}" เรียบร้อยแล้ว')
            return redirect('staff_category_list')
    else:
        form = CategoryForm(instance=category)
    
    return render(request, 'libarybook/staff/category_form.html', {
        'form': form,
        'category': category,
        'title': 'แก้ไขหมวดหมู่'
    })

@librarian_required
def category_delete(request, pk):
    """ลบหมวดหมู่"""
    category = get_object_or_404(Category, pk=pk)
    
    if request.method == 'POST':
        name = category.name
        category.delete()
        messages.success(request, f'ลบหมวดหมู่ "{name}" เรียบร้อยแล้ว')
        return redirect('staff_category_list')
    
    return render(request, 'libarybook/staff/category_confirm_delete.html', {
        'category': category
    })

@librarian_required
def borrow_book(request, book_id):
    """ให้สมาชิกยืมหนังสือ"""
    book = get_object_or_404(Book, id=book_id)
    
    if request.method == 'POST':
        member_id = request.POST.get('member_id')
        if not member_id:
            messages.error(request, 'กรุณาเลือกสมาชิกที่ต้องการยืมหนังสือ')
            return redirect('staff_book_list')
            
        member = get_object_or_404(Member, id=member_id)
        
        # ตรวจสอบว่าหนังสือพร้อมให้ยืมหรือไม่
        if not book.is_available:
            messages.error(request, 'หนังสือเล่มนี้ไม่พร้อมให้ยืม')
            return redirect('staff_book_list')
        
        # ตรวจสอบสถานะสมาชิก
        if not member.is_active:
            messages.error(request, 'สมาชิกถูกระงับการใช้งาน ไม่สามารถยืมหนังสือได้')
            return redirect('staff_book_list')
            
        # ตรวจสอบจำนวนหนังสือที่ยืมได้
        active_loans = Borrowing.objects.filter(member=member, status='borrowed').count()
        if active_loans >= member.get_max_books():
            messages.error(request, f'สมาชิกยืมหนังสือครบ {member.get_max_books()} เล่มแล้ว')
            return redirect('staff_book_list')
        
        # คำนวณวันกำหนดส่ง
        borrow_date = timezone.now().date()
        due_date = borrow_date + timezone.timedelta(days=member.get_loan_days())
        
        # สร้างรายการยืม
        Borrowing.objects.create(
            member=member,
            book=book,
            borrow_date=borrow_date,
            due_date=due_date,
            status='borrowed'
        )
        
        # อัพเดทสถานะหนังสือ
        book.quantity -= 1
        if book.quantity == 0:
            book.is_available = False
        book.save()
        
        messages.success(request, f'{member.user.get_full_name()} ได้ยืมหนังสือ "{book.title}" เรียบร้อยแล้ว')
        return redirect('staff_book_list')
    
    # ดึงรายชื่อสมาชิกที่ active
    members = Member.objects.filter(is_active=True)
    
    return render(request, 'libarybook/staff/borrow_form.html', {
        'book': book,
        'members': members
    })

@librarian_required
def member_list(request):
    """จัดการสมาชิก"""
    query = request.GET.get('q', '')
    member_type = request.GET.get('type', '')
    status = request.GET.get('status', '')
    
    members = Member.objects.select_related('user')
    
    if query:
        members = members.filter(
            Q(user__first_name__icontains=query) |
            Q(user__last_name__icontains=query) |
            Q(user__email__icontains=query) |
            Q(phone__icontains=query)
        )
    
    if member_type:
        members = members.filter(member_type=member_type)
    
    if status:
        members = members.filter(member_status=status)
    
    return render(request, 'libarybook/staff/member_list.html', {
        'members': members,
        'query': query,
        'selected_type': member_type,
        'selected_status': status
    })

@librarian_required
def edit_member(request, member_id):
    """แก้ไขข้อมูลสมาชิก"""
    member = get_object_or_404(Member, id=member_id)
    
    if request.method == 'POST':
        form = MemberForm(request.POST, instance=member)
        if form.is_valid():
            member = form.save()
            messages.success(request, f'แก้ไขข้อมูลสมาชิก "{member.user.get_full_name()}" เรียบร้อยแล้ว')
            return redirect('staff_member_list')
    else:
        form = MemberForm(instance=member)
    
    return render(request, 'libarybook/staff/member_form.html', {
        'form': form,
        'member': member,
        'title': 'แก้ไขข้อมูลสมาชิก'
    })

@librarian_required
def loan_list(request):
    """รายการยืม-คืนทั้งหมด"""
    query = request.GET.get('q', '')
    status = request.GET.get('status', '')
    
    loans = Borrowing.objects.select_related('member__user', 'book')
    
    if query:
        loans = loans.filter(
            Q(member__user__first_name__icontains=query) |
            Q(member__user__last_name__icontains=query) |
            Q(book__title__icontains=query)
        )
    
    if status:
        loans = loans.filter(status=status)
    
    return render(request, 'libarybook/staff/loan_list.html', {
        'loans': loans,
        'query': query,
        'selected_status': status
    })

@librarian_required
def extend_loan(request, loan_id):
    """ขยายเวลาการยืมโดยเจ้าหน้าที่"""
    loan = get_object_or_404(Borrowing, id=loan_id)
    
    if loan.status != 'borrowed':
        messages.error(request, 'ไม่สามารถขยายเวลาการยืมได้ เนื่องจากสถานะไม่ถูกต้อง')
        return redirect('staff_loan_list')
    
    if loan.extended:
        messages.error(request, 'ไม่สามารถขยายเวลาได้อีก เนื่องจากเคยขยายเวลาไปแล้ว')
        return redirect('staff_loan_list')
    
    # ขยายเวลาการยืมตามประเภทสมาชิก
    extension_days = loan.member.get_loan_days()
    loan.due_date = loan.due_date + timedelta(days=extension_days)
    loan.extended = True
    loan.save()
    
    messages.success(request, f'ขยายเวลาการยืมให้ {loan.member.user.get_full_name()} สำเร็จ กำหนดคืนใหม่: {loan.due_date:%d/%m/%Y}')
    return redirect('staff_loan_list')

@librarian_required
def return_book(request, loan_id):
    """รับคืนหนังสือ"""
    loan = get_object_or_404(Borrowing, id=loan_id)
    
    if loan.status != 'borrowed':
        messages.error(request, 'หนังสือเล่มนี้ถูกคืนไปแล้ว')
        return redirect('staff_loan_list')
    
    # คำนวณค่าปรับ (ถ้ามี)
    if loan.due_date < datetime.now().date():
        days_late = (datetime.now().date() - loan.due_date).days
        fine_per_day = 5  # ค่าปรับต่อวัน
        loan.fine_amount = days_late * fine_per_day
    
    loan.return_date = datetime.now().date()
    loan.status = 'returned'
    loan.save()
    
    # อัพเดตจำนวนหนังสือ
    book = loan.book
    book.quantity += 1
    book.save()
    
    messages.success(request, f'รับคืนหนังสือ "{book.title}" เรียบร้อยแล้ว')
    if loan.fine_amount > 0:
        messages.warning(request, f'มีค่าปรับ {loan.fine_amount} บาท')
    
    return redirect('staff_loan_list')

@librarian_required
def dashboard(request):
    """หน้าแดชบอร์ดสำหรับเจ้าหน้าที่"""
    # สถิติทั่วไป
    total_books = Book.objects.count()
    total_members = Member.objects.filter(is_active=True).count()
    active_loans = Borrowing.objects.filter(status='borrowed').count()
    overdue_loans = Borrowing.objects.filter(
        status='borrowed',
        due_date__lt=datetime.now().date()
    ).count()
    
    # หนังสือที่ถูกยืมมากที่สุด
    popular_books = Book.objects.annotate(
        loan_count=Count('borrowings')
    ).order_by('-loan_count')[:5]
    
    # สมาชิกที่ยืมบ่อย
    active_members = Member.objects.annotate(
        loan_count=Count('borrowings')
    ).order_by('-loan_count')[:5]
    
    # การยืมล่าสุด
    recent_loans = Borrowing.objects.select_related(
        'member__user', 'book'
    ).order_by('-borrow_date')[:10]
    
    return render(request, 'libarybook/staff/dashboard.html', {
        'total_books': total_books,
        'total_members': total_members,
        'active_loans': active_loans,
        'overdue_loans': overdue_loans,
        'popular_books': popular_books,
        'active_members': active_members,
        'recent_loans': recent_loans
    })