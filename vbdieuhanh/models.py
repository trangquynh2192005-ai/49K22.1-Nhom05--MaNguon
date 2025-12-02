from django.db import models
from django.contrib.auth.models import User as auth_User
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.apps import apps
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()
CATEGORY_CHOICES = [
    ('NoiBo', 'Văn bản nội bộ'),
    ('Den', 'Văn bản đến'),
    ('Di', 'Văn bản đi'),
]
URGENCY_CHOICES = [
    ('Cao', 'Cao'),
    ('Thường', 'Thường'),
]
ROLES_CHOICES = [
    ('Xử lý chính', 'Xử lý chính'),
    ('Phối hợp', 'Phối hợp'),
    ('Xem để biết', 'Xem để biết'),
]
STATUS_CHOICES = [
    ('Đã xử lý', 'Đã xử lý'),
    ('Đang xử lý', 'Đang xử lý'),
    ('Chưa xử lý', 'Chưa xử lý'),
    ('Đã duyệt', 'Đã duyệt'),
]
STATUS2_CHOICES = [
   ('Draft', 'Bản nháp'),
   ('Published', 'Đã phát hành'),
]
GENDER_CHOICES = (
    ('Nam', 'Nam'),
    ('Nữ', 'Nữ'),
    ('Khác', 'Khác'),
)
EDUCATION_CHOICES = (
    ('CD', 'Cao đẳng'),
    ('DH', 'Đại học'),
)
ROLE_CHOICES = (
    ('vanthu', 'Văn Thư'),
    ('bangiamdoc', 'Ban Giám Đốc'),
    ('nhanvien', 'Nhân Viên'),
    ('truongphong', 'Trưởng Phòng'),
)
CAP_DO_CHOICES = ( # Đổi từ {} sang ()
    ('BT', 'Bình thường'),
    ('KT', 'Khẩn'),
    ('HT', 'Hỏa tốc'),
)
TRANG_THAI_CHOICES = [
    ('gui_moi', 'Mới tạo/Chờ xử lý'),
    ('chuyen_xl', 'Đã chuyển xử lý'),
    ('cho_cap_so', 'Chờ Văn thư cấp số'),
    ('da_cap_so', 'Đã cấp số/Hoàn thành'),
    ('da_nhan', 'Đã nhận (Đến)'),
]

class UserProfile(models.Model):
    user = models.OneToOneField(auth_User, on_delete=models.CASCADE, primary_key=True, verbose_name=_("Người dùng"))
    department = models.CharField("Phòng ban", max_length=100, blank=True, null=True)
    last_name = models.CharField("Họ", max_length=50, blank=True, null=True)
    first_name = models.CharField("Tên", max_length=50, blank=True, null=True)
    phone_number = models.CharField("Điện thoại", max_length=15, blank=True, null=True)
    gender = models.CharField("Giới tính", max_length=5, choices=GENDER_CHOICES, blank=True, null=True)
    date_of_birth = models.DateField("Ngày sinh", blank=True, null=True)
    ethnic_group = models.CharField("Dân tộc", max_length=50, blank=True, null=True)
    address = models.CharField("Địa chỉ", max_length=255, blank=True, null=True)
    educational_level = models.CharField("Trình độ học vấn", max_length=100, choices=EDUCATION_CHOICES, blank=True, null=True)
    cccd_number = models.CharField("Số CCCD/CMND", max_length=20, blank=True, null=True, unique=True)
    cccd_issue_date = models.DateField("Ngày cấp CCCD/CMND", blank=True, null=True)
    avatar = models.ImageField("Ảnh đại diện", upload_to='avatars/', blank=True, null=True)
    signature_image = models.ImageField("Ảnh chữ ký", upload_to='signatures/', blank=True, null=True)
    role = models.CharField("Chức vụ", max_length=20, choices=ROLE_CHOICES)
    def __str__(self):
        return f"{self.last_name} {self.first_name}"

# Quản lý
class Department(models.Model):
    DepartmentID = models.CharField("Mã phòng ban", max_length=12, primary_key=True)
    DepartmentName = models.CharField("Tên phòng ban",max_length=50)
    Manager = models.CharField("Trưởng phòng", max_length=50)
    Phone = models.CharField("Số điện thoại", max_length=10)
    def __str__(self):
        return self.DepartmentName

class Employee(models.Model):
    EmployeeID = models.CharField("Mã nhân viên", max_length=12, primary_key=True)
    EmployeeName = models.CharField("Tên nhân viên",max_length=50)
    Department = models.ForeignKey(Department, on_delete=models.PROTECT, max_length=50)
    Position = models.CharField("Chức vụ", max_length=50)
    First_day_of_Work = models.DateField("Ngày vào làm")
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    def __str__(self):
        return self.EmployeeName

class DocumentType(models.Model):
    DocumentTypeID = models.CharField("Mã loại văn bản", max_length=12, primary_key=True)
    DocumentTypeName = models.CharField("Tên loại văn bản",max_length=20)
    Description = models.TextField("Mô tả", blank=True, null=True)
    def __str__(self):
        return self.DocumentTypeName

# Văn bản đến
class DocumentIncome(models.Model):
    DocumentIncomeID = models.AutoField("Mã văn bản đến", primary_key=True)
    Category = models.CharField("Danh mục", max_length=20, choices=CATEGORY_CHOICES)
    DocumentType = models.ForeignKey(DocumentType, on_delete=models.PROTECT, verbose_name='Loại văn bản')
    Symbol = models.CharField("Số ký hiệu", max_length=10)
    IssuedDate = models.DateField("Ngày ban hành")
    ReplyDate = models.DateField("Hạn trả lời")
    Urgency = models.CharField("Độ khẩn", max_length=10, choices=URGENCY_CHOICES)
    Signer = models.ForeignKey(UserProfile, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Người ký duyệt", related_name='signed_documents')
    IssuePlace = models.CharField("Nơi ban hành", max_length=50)
    PageCount = models.IntegerField("Số trang")
    IncomingNumber = models.IntegerField("Số đến")
    Leader = models.ForeignKey(UserProfile, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Lãnh đạo phê duyệt", related_name='led_documents')
    File = models.FileField(upload_to='vanbanden/', null=True, blank=True)
    Abstract = models.TextField("Trích yếu")
    Summary = models.TextField("Nội dung")
    status = models.CharField("Tình trạng", max_length=50, choices=STATUS_CHOICES)
    def __str__(self):
        return self.Category

class DocumentTransferIncome(models.Model):
    document = models.ForeignKey(DocumentIncome, on_delete=models.CASCADE, related_name='transfers')
    sender = models.ForeignKey(UserProfile, on_delete=models.PROTECT, related_name='sent_transfers')
    receiver = models.ForeignKey(UserProfile, on_delete=models.PROTECT, related_name='received_transfers')
    role = models.CharField("Vai trò", max_length=50, choices=ROLES_CHOICES)
    note = models.TextField("Nội dung xử lý", blank=True)
    status = models.CharField("Tình trạng", max_length=50, choices=STATUS_CHOICES, default='Chưa xử lý')
    transfer_date = models.DateTimeField(auto_now_add=True)
    File = models.FileField("Bổ sung thêm file:", upload_to='vanbanden_bosung/', null=True, blank=True)
    def __str__(self):
        return f"{self.document.Symbol} → {self.receiver.EmployeeName}"

class DocumentReplyIncome(models.Model):
    document = models.ForeignKey(DocumentIncome, on_delete=models.CASCADE, related_name='replies')
    sender = models.ForeignKey(UserProfile, on_delete=models.PROTECT, related_name='sent_replies', verbose_name="Người gửi")
    receiver = models.ForeignKey(UserProfile, on_delete=models.PROTECT, related_name='received_replies', verbose_name="Người nhận")
    content = models.TextField("Nội dung phản hồi/xử lý")
    reply_date = models.DateTimeField(auto_now_add=True)
    File = models.FileField("File đính kèm", upload_to='replies_income/', null=True, blank=True)

    def __str__(self):
        return f"Phản hồi cho {self.document.Symbol} từ {self.sender}"

# Văn bản đi
STATUS3_CHOICES = [
  ('Chờ xử lý', 'Chờ xử lý'),
  ('Đã xử lý', 'Đã xử lý'),
  ('Đã phát hành', 'Đã phát hành'),
  ('Đã duyệt', 'Đã duyệt'),
]


class DocumentOut(models.Model):
   DocumentOutID = models.AutoField("Mã văn bản đi", primary_key=True)
   DocumentType = models.ForeignKey(DocumentType, on_delete=models.PROTECT)
   Symbol = models.CharField("Số ký hiệu", max_length=10)
   IssuedDate = models.DateField("Ngày ban hành")
   ExpiredDate = models.DateField("Ngày hết hiệu lực")
   Receiver = models.CharField("Người nhận", max_length=255)
   Urgency = models.CharField("Độ khẩn", max_length=10, choices=CAP_DO_CHOICES)
   Signer = models.CharField("Người ký duyệt", max_length=50)
   IssuePlace = models.CharField("Nơi ban hành", max_length=50)
   PageCount = models.IntegerField("Số trang")
   IncomingNumber = models.IntegerField("Số đến")
   File = models.FileField(upload_to='vanbandi/', null=True, blank=True)
   Abstract = models.TextField("Trích yếu")
   Summary = models.TextField("Nội dung")
   Status3= models.CharField("Tình trạng", max_length=50, choices=STATUS3_CHOICES, default='Chờ xử lý')
   def __str__(self):
       return self

class DocumentTransferOut(models.Model):
    document = models.ForeignKey(DocumentOut, on_delete=models.CASCADE, related_name='transfers_out')

    # ✅ SỬA LỖI NAMEERROR: Thay UserProfile bằng chuỗi 'UserProfile'
    sender = models.ForeignKey('UserProfile', on_delete=models.PROTECT, related_name='sent_transfers_out')
    receiver = models.ForeignKey('UserProfile', on_delete=models.PROTECT, related_name='received_transfers_out')

    role = models.CharField("Vai trò", max_length=50, choices=ROLES_CHOICES)
    note = models.TextField("Nội dung xử lý", blank=True)
    status = models.CharField("Tình trạng", max_length=50, choices=STATUS_CHOICES, default='Đang xử lý')
    transfer_date = models.DateTimeField(auto_now_add=True)
    File = models.FileField("Bổ sung thêm file:", upload_to='files/', null=True, blank=True)

    def __str__(self):
        # ⚠️ LỖI TIỀM ẨN: TRƯỜNG EmployeeName KHÔNG TỒN TẠI TRONG UserProfile
        # Bạn nên sửa thành: self.receiver.last_name hoặc self.receiver.first_name
        # Tạm thời để tránh lỗi, tôi sửa lại như sau:
        return f"{self.document.Symbol} → {self.receiver.last_name} {self.receiver.first_name}"

class DocumentReplyOut(models.Model):
    document = models.ForeignKey('DocumentOut',on_delete=models.CASCADE,related_name='replies_out')
    sender = models.ForeignKey(UserProfile,on_delete=models.CASCADE, related_name='sent_document_replies_out')
    receiver = models.ForeignKey(UserProfile,on_delete=models.SET_NULL,null=True,blank=True,related_name='received_document_replies_out')
    content = models.TextField()
    File = models.FileField(upload_to='reply_attachments/outbound/',null=True,blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['created_at']
        verbose_name = 'Phản hồi Văn bản đi'
        verbose_name_plural = 'Lịch sử Phản hồi Văn bản đi'
    def __str__(self):
        return f"Phản hồi cho {self.document.Symbol} | Người gửi: {self.sender.get_full_name()}"

# Văn bản nội bộ
class VanBanNoiBo(models.Model):
    # CHOICES: Các giá trị cố định để lọc trên các tab (Đã gửi, Cấp số)
    TRANG_THAI_CHOICES = (
        ('cho_cap_so', 'Chờ Văn thư cấp số'),
        ('da_cap_so', 'Đã được cấp số'),
        ('da_chuyen_xu_ly', 'Đã chuyển xử lý'),
        ('tra_lai', 'Trả lại'),
    )
    CAP_DO_CHOICES = (
        ('BT', 'Bình thường'),
        ('KT', 'Khẩn'),
        ('HT', 'Hỏa tốc'),
    )
    # CÁC TRƯỜNG DỮ LIỆU CHÍNH
    trich_yeu = models.TextField(verbose_name="Trích yếu")
    so_hieu = models.CharField(max_length=50, blank=True, null=True, verbose_name="Số ký hiệu")

    # Thông tin cơ bản từ Form Gửi Văn bản
    phong_ban_ban_hanh = models.ForeignKey('Department', on_delete=models.PROTECT, related_name='vanban_ban_hanh', verbose_name="Phòng ban ban hành")
    noi_luu_ban_chinh = models.ForeignKey('Department', on_delete=models.PROTECT, related_name='vanban_noi_luu', verbose_name="Nơi lưu bản chính")
    nguoi_ky_van_ban = models.ForeignKey('UserProfile', on_delete=models.PROTECT, related_name='vanban_nguoi_ky', verbose_name="Người ký văn bản")

    # 🚨 ĐÃ THÊM: Trường mới phong_ban_nhan
    phong_ban_nhan = models.ForeignKey('Department', on_delete=models.PROTECT, related_name='vanban_nhan_truc_tiep', verbose_name="Phòng ban nhận", null=True, blank=True)

    # 🚨 ĐÃ LOẠI BỎ: linh_vuc và loai_van_ban khỏi Model
    # loai_van_ban = models.ForeignKey('DocumentType', on_delete=models.PROTECT, verbose_name="Loại văn bản", null=True, blank=True)
    # linh_vuc = models.ForeignKey('LinhVuc', on_delete=models.PROTECT, verbose_name="Lĩnh vực văn bản", null=True, blank=True)
    cap_do = models.CharField(max_length=2, choices=CAP_DO_CHOICES, default='BT', verbose_name="Cấp độ")

    # TRƯỜNG LIÊN KẾT & TRẠNG THÁI LUỒNG
    nguoi_gui = models.ForeignKey(User, on_delete=models.CASCADE, related_name='vanban_da_gui', verbose_name="Người gửi")
    trang_thai = models.CharField(max_length=20, choices=TRANG_THAI_CHOICES, default='cho_cap_so', verbose_name="Trạng thái văn bản")
    ngay_gui = models.DateTimeField(default=timezone.now, verbose_name="Ngày gửi")

    # Trường File đính kèm
    file_dinh_kem = models.FileField(upload_to='vbnoidbo_files/', blank=True, null=True, verbose_name="File đính kèm")
    class Meta:
        verbose_name = "Văn bản nội bộ"
        verbose_name_plural = "Văn bản nội bộ"
        ordering = ['-ngay_gui']
    def __str__(self):
        return f"{self.so_hieu or '(Chưa có SH)'} - {self.trich_yeu}"


class VanBanXuLy(models.Model):
    TRANG_THAI_XU_LY_CHOICES = (
        ('chua_xem', 'Chưa xem'),
        ('da_xem', 'Đã xem'),
        ('dang_xu_ly', 'Đang xử lý'),
        ('da_hoan_thanh', 'Đã hoàn thành'),
    )

    # Văn bản được xử lý
    van_ban = models.ForeignKey('VanBanNoiBo', on_delete=models.CASCADE, related_name='qua_trinh_xu_ly', verbose_name="Văn bản")

    # Người được phân công xử lý (Người nhận)
    nguoi_nhan = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='vanban_duoc_nhan', verbose_name="Người nhận")

    # Trạng thái xử lý của riêng người này
    trang_thai_xu_ly = models.CharField(max_length=20, choices=TRANG_THAI_XU_LY_CHOICES, default='chua_xem', verbose_name="Trạng thái xử lý")
    ngay_nhan = models.DateTimeField(default=timezone.now, verbose_name="Ngày nhận")
    han_xu_ly = models.DateField(blank=True, null=True, verbose_name="Hạn xử lý")
    y_kien = models.TextField(blank=True, null=True, verbose_name="Ý kiến xử lý")
    class Meta:
        verbose_name = "Quá trình xử lý văn bản"
        verbose_name_plural = "Quá trình xử lý văn bản"
        # Đảm bảo một người nhận chỉ có một bản ghi xử lý duy nhất cho một văn bản
        unique_together = ('van_ban', 'nguoi_nhan')
        ordering = ['-ngay_nhan']
    def __str__(self):
        return f"{self.van_ban.trich_yeu} - {self.nguoi_nhan.username} ({self.get_trang_thai_xu_ly_display()})"


class DocumentTransferInternal(models.Model):
    document = models.ForeignKey('VanBanNoiBo', on_delete=models.CASCADE,  # Thay DocumentInternal bằng VanBanNoiBo
                                 related_name='transfers_internal')
    sender = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name='sent_internal_transfers')

    # 💥 ĐÃ SỬA LỖI IntegrityError: Thêm null=True và blank=True
    # Vì VanBanXuLy đã ghi nhận người nhận, trường này có thể rỗng khi chuyển nhiều người.
    receiver = models.ForeignKey(
        Employee,
        on_delete=models.PROTECT,
        related_name='received_internal_transfers',
        null=True,  # Cho phép giá trị NULL trong database
        blank=True  # Cho phép giá trị rỗng trong form
    )

    role = models.CharField("Vai trò", max_length=50, choices=ROLES_CHOICES)
    note = models.TextField("Nội dung xử lý", blank=True)
    status = models.CharField("Tình trạng", max_length=50, choices=STATUS_CHOICES, default='Chưa xử lý')
    transfer_date = models.DateTimeField(auto_now_add=True)
    File = models.FileField("Bổ sung thêm file:", upload_to='vanbannoibo_bosung/', null=True, blank=True)

    class Meta:
        verbose_name_plural = "Chuyển tiếp Văn bản nội bộ"

    def __str__(self):
        # Sửa __str__ để an toàn hơn khi receiver có thể là NULL
        receiver_name = self.receiver.EmployeeName if self.receiver else "Nhiều người nhận"
        return f"{self.document.Symbol} → {receiver_name}"
