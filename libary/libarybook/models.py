import datetime
from django.db import models

from django.contrib.auth.models import User

# ตาราง 1: Category (หมวดหมู่หนังสือ)
class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name="ชื่อหมวดหมู่")
    description = models.TextField(verbose_name="คำอธิบาย")
    is_active = models.BooleanField(default=True, verbose_name="เปิดใช้งาน")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "หมวดหมู่"
        verbose_name_plural = "หมวดหมู่"
    
    def __str__(self):
        return self.name

# ตาราง 2: Book (หนังสือ)
class Book(models.Model):
    CONDITION_CHOICES = [
        ('new', 'ใหม่'),
        ('good', 'สภาพดี'),
        ('fair', 'สภาพปานกลาง'),
        ('poor', 'สภาพไม่ดี'),
    ]
    
    title = models.CharField(max_length=200, verbose_name="ชื่อหนังสือ")
    author = models.CharField(max_length=150, verbose_name="ผู้แต่ง")
    isbn = models.CharField(max_length=13, unique=True, verbose_name="ISBN")
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='books', verbose_name="หมวดหมู่")
    publication_date = models.DateField(verbose_name="วันที่พิมพ์")
    quantity = models.IntegerField(default=1, verbose_name="จำนวน")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="ราคา")
    condition = models.CharField(max_length=10, choices=CONDITION_CHOICES, default='new', verbose_name="สภาพ")
    description = models.TextField(verbose_name="รายละเอียด")
    is_available = models.BooleanField(default=True, verbose_name="พร้อมให้ยืม")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "หนังสือ"
        verbose_name_plural = "หนังสือ"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.author}"

# ตาราง 3: Member (สมาชิก)
class Member(models.Model):
    MEMBER_TYPE_CHOICES = [
        ('student', 'นักเรียน/นักศึกษา'),
        ('teacher', 'ครู/อาจารย์'),
        ('general', 'บุคคลทั่วไป'),
    ]

    MEMBER_STATUS_CHOICES = [
        ('active', 'ใช้งานได้'),
        ('expired', 'หมดอายุ'),
        ('suspended', 'ระงับการใช้งาน'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='member_profile')
    phone = models.CharField(max_length=15, verbose_name="เบอร์โทรศัพท์")
    address = models.TextField(verbose_name="ที่อยู่")
    member_type = models.CharField(max_length=20, choices=MEMBER_TYPE_CHOICES, verbose_name="ประเภทสมาชิก")
    date_of_birth = models.DateField(verbose_name="วันเกิด")
    registration_date = models.DateField(auto_now_add=True, verbose_name="วันที่สมัคร")
    expiration_date = models.DateField(verbose_name="วันหมดอายุ", null=True)
    member_status = models.CharField(max_length=20, choices=MEMBER_STATUS_CHOICES, default='active', verbose_name="สถานะสมาชิก")
    is_active = models.BooleanField(default=True, verbose_name="สถานะเปิดใช้งาน")
    
    def get_max_books(self):
        """จำนวนหนังสือที่ยืมได้สูงสุด"""
        limits = {
            'student': 3,
            'teacher': 5,
            'general': 2
        }
        return limits.get(self.member_type, 2)
    
    def get_loan_days(self):
        """ระยะเวลาการยืมสูงสุด (วัน)"""
        days = {
            'student': 7,
            'teacher': 14,
            'general': 7
        }
        return days.get(self.member_type, 7)
    
    def can_reserve(self):
        """ตรวจสอบสิทธิ์การจองหนังสือ"""
        return self.member_type == 'teacher'
    
    def is_membership_valid(self):
        """ตรวจสอบอายุสมาชิก"""
        return self.member_status == 'active' and \
               (self.expiration_date is None or self.expiration_date >= datetime.now().date())
    
    class Meta:
        verbose_name = "สมาชิก"
        verbose_name_plural = "สมาชิก"
    
    def __str__(self):
        return f"{self.user.get_full_name()} ({self.get_member_type_display()})"

# ตาราง 4: Borrowing (การยืมหนังสือ)
class Borrowing(models.Model):
    STATUS_CHOICES = [
        ('borrowed', 'กำลังยืม'),
        ('returned', 'คืนแล้ว'),
        ('overdue', 'เกินกำหนด'),
    ]
    
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='borrowings', verbose_name="สมาชิก")
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='borrowings', verbose_name="หนังสือ")
    borrow_date = models.DateField(auto_now_add=True, verbose_name="วันที่ยืม")
    due_date = models.DateField(verbose_name="กำหนดคืน")
    return_date = models.DateField(null=True, blank=True, verbose_name="วันที่คืน")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='borrowed', verbose_name="สถานะ")
    notes = models.TextField(blank=True, verbose_name="หมายเหตุ")
    fine_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="ค่าปรับ")
    extended = models.BooleanField(default=False, verbose_name="ขยายเวลาแล้ว")
    
    class Meta:
        verbose_name = "การยืมหนังสือ"
        verbose_name_plural = "การยืมหนังสือ"
        ordering = ['-borrow_date']
    
    def __str__(self):
        return f"{self.member.user.username} ยืม {self.book.title}"

# ตาราง 5: Reservation (การจองหนังสือ)
class Reservation(models.Model):
    STATUS_CHOICES = [
        ('pending', 'รอหนังสือ'),
        ('fulfilled', 'ได้รับหนังสือแล้ว'),
        ('cancelled', 'ยกเลิก'),
        ('expired', 'หมดอายุ'),
    ]
    
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='reservations', verbose_name="สมาชิก")
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='reservations', verbose_name="หนังสือ")
    reservation_date = models.DateTimeField(auto_now_add=True, verbose_name="วันที่จอง")
    expiration_date = models.DateField(verbose_name="วันหมดอายุการจอง")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="สถานะ")
    notes = models.TextField(blank=True, verbose_name="หมายเหตุ")
    
    class Meta:
        verbose_name = "การจองหนังสือ"
        verbose_name_plural = "การจองหนังสือ"
        ordering = ['-reservation_date']
    
    def __str__(self):
        return f"{self.member.user.username} จอง {self.book.title}"
