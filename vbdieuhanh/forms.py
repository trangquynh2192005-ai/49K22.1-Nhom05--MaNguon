from django import forms
from django.contrib.auth.models import User
from .models import DocumentIncome, DocumentTransferIncome, DocumentReplyIncome, DocumentTransferOut, DocumentOut, Department, DocumentType, Employee, UserProfile, VanBanNoiBo, VanBanXuLy, DocumentReplyOut
from django.contrib.auth import get_user_model

class UserUpdateForm(forms.ModelForm):
   class Meta:
       model = User
       fields = ['first_name', 'last_name', 'email']
       widgets = {
           'first_name': forms.TextInput(attrs={'class': 'form-control'}),
           'last_name': forms.TextInput(attrs={'class': 'form-control'}),
           'email': forms.EmailInput(attrs={'class': 'form-control'}),
       }


class UserProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = [
            'phone_number', 'gender', 'date_of_birth',
            'ethnic_group', 'address', 'educational_level',
            'avatar', 'signature_image','cccd_number','cccd_issue_date'
        ]

        widgets = {
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'ethnic_group': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.TextInput(attrs={'class': 'form-control'}),
            'educational_level': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)


User = get_user_model()

# Quản lý
class DepartmentForm(forms.ModelForm):
   class Meta:
       model = Department
       fields = ['DepartmentID', 'DepartmentName', 'Manager', 'Phone']
       labels = {
           'DepartmentID': 'Mã phòng ban',
           'DepartmentName': 'Tên phòng ban',
           'Manager': 'Trưởng phòng',
           'Phone': 'Số điện thoại',
       }
       widgets = {
           'DepartmentID': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nhập mã phòng ban'}),
           'DepartmentName': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nhập tên phòng ban'}),
           'Manager': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nhập tên trưởng phòng'}),
           'Phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nhập số điện thoại'}),
       }


class DocumentTypeForm(forms.ModelForm):
   class Meta:
       model = DocumentType
       fields = ['DocumentTypeID', 'DocumentTypeName', 'Description']
       labels = {
           'DocumentTypeID': 'Mã loại văn bản',
           'DocumentTypeName': 'Tên loại văn bản',
           'Description': 'Mô tả',
       }
       widgets = {
           'DocumentTypeID': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nhập mã loại văn bản'}),
           'DocumentTypeName': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nhập tên loại văn bản'}),
           'Description': forms.Textarea(attrs={'class': 'form-control', 'placeholder': 'Nhập mô tả', 'style': 'width:100%; height:100px; resize:none;'}),
       }


class EmployeeForm(forms.ModelForm):
   class Meta:
       model = Employee
       fields = [
           'EmployeeID',
           'EmployeeName',
           'Department',
           'Position',
           'First_day_of_Work',
       ]
       widgets = {
           'First_day_of_Work': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
           'EmployeeID': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nhập mã nhân viên'}),
           'EmployeeName': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nhập tên nhân viên'}),
           'Department': forms.Select(attrs={'class': 'form-select'}),
           'Position': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nhập chức vụ'}),
       }



# Văn bản đến
class DocumentIncomeForm(forms.ModelForm):
    # Ghi đè trường Leader
    Leader = forms.ModelChoiceField(
        queryset=UserProfile.objects.filter(role='bangiamdoc'),
        label="Lãnh đạo phê duyệt",
        required=False,  # Vì Leader trong model là null=True, blank=True
        widget=forms.Select(attrs={'class': 'form-select', 'placeholder': 'Lãnh đạo phê duyệt'}),
    )

    class Meta:
        model = DocumentIncome
        fields = '__all__'
        exclude = ('status',)
        widgets = {
            'Category': forms.Select(attrs={'class': 'form-select'}),
            'DocumentType': forms.Select(attrs={'class': 'form-select'}),
            'Urgency': forms.Select(attrs={'class': 'form-select'}),
            'Symbol': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nhập số ký hiệu'}),
            'IssuedDate': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'ReplyDate': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            # 'Leader' đã được ghi đè ở trên, bỏ khỏi widgets ở đây nếu bạn muốn sử dụng ModelChoiceField
            'IssuePlace': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nơi ban hành'}),
            'Abstract': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Trích yếu nội dung...'}),
            'Summary': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Nhập nội dung...'}),
            'Signer': forms.Select(attrs={'class': 'form-select'}),
            'PageCount': forms.NumberInput(attrs={'class': 'form-control'}),
            'IncomingNumber': forms.NumberInput(attrs={'class': 'form-control'}),
            'File': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

    # Ghi chú: Nếu bạn muốn giữ lại widget của Leader như ban đầu, bạn chỉ cần **xóa**
    # 'Leader': forms.Select(attrs={'class': 'form-select', 'placeholder': 'Lãnh đạo phê duyệt'}),
    # ra khỏi `widgets` trong `Meta` vì nó đã được ghi đè ở ngoài lớp `Meta`.


class DocumentTransferIncomeForm(forms.ModelForm):
    class Meta:
        model = DocumentTransferIncome
        fields = [ 'note', 'File']
        widgets = {
            'note': forms.Textarea(attrs={'rows': 3, 'class': 'form-control', 'placeholder': 'Nhập nội dung xử lý...'}),
            'File': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }


class DocumentReplyIncomeForm(forms.ModelForm):
    class Meta:
        model = DocumentReplyIncome
        fields = ['content', 'File']
        widgets = {
            'content': forms.Textarea(attrs={'rows': 3, 'class': 'form-control', 'placeholder': 'Nhập nội dung phản hồi...'}),
            'File': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }


class TraLaiVanThuForm(forms.Form):
    # 1. Trường lý do trả lại (bắt buộc)
    # Dùng forms.CharField với widget là Textarea để tạo ô nhập liệu lớn
    ly_do_tra_lai = forms.CharField(
        label='Lý do Trả lại/Yêu cầu Chỉnh sửa',
        widget=forms.Textarea(attrs={'rows': 5, 'class': 'form-control'}),
        required=True,
        error_messages={'required': 'Vui lòng nhập lý do trả lại văn bản.'}
    )

    # 2. Trường file đính kèm (không bắt buộc)
    file_dinh_kem = forms.FileField(
        label='File đính kèm',
        required=False,
        widget=forms.FileInput(attrs={'class': 'form-control'})
    )



# Văn bản đi
class AssignSymbolForm(forms.ModelForm):
    """
    Form dùng để Văn thư nhập Số Ký hiệu, Ngày ban hành, Người ký duyệt (nếu cần đổi), v.v.
    """

    class Meta:
        model = DocumentOut
        fields = [
            'DocumentType',  # Thường là Foreign Key (Select Box)
            'Symbol',  # Số ký hiệu (Chính thức)
            'IssuedDate',  # Ngày ban hành (Ngày cấp số)
            'Signer',  # Người ký duyệt
            'IssuePlace',  # Nơi ban hành
        ]
        widgets = {
            'IssuedDate': forms.DateInput(attrs={'type': 'date', 'placeholder': 'nn/mm/yyyy'}),
        }

# Lưu ý: Vì Symbol (Số ký hiệu) của bạn có max_length=10, nên Văn thư sẽ chỉ được nhập tối đa 10 ký tự.

class AssignSymbolForm(forms.ModelForm):
    class Meta:
        model = DocumentOut
        fields = ['Symbol', 'IssuedDate']  # Đưa các trường cần nhập khi cấp số vào đây
        widgets = {
            'IssuedDate': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'Symbol': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nhập số ký hiệu'}),
        }


# --- FORM CẤP SỐ KÝ HIỆU (Văn thư) ---
class DocumentOutAssignSymbolForm(forms.ModelForm):
    class Meta:
        model = DocumentOut
        # Chỉ bao gồm các trường cần thiết cho việc cấp số/phát hành
        fields = [
            'Symbol',  # Số ký hiệu
            'IssuedDate',  # Ngày ban hành
            'IssuePlace',  # Nơi ban hành
            'PageCount',  # Số trang
            'File'  # File văn bản cuối cùng (nếu có cập nhật)
        ]

        # Thiết lập widget và label
        widgets = {
            'Symbol': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nhập số/ký hiệu'}),
            'IssuedDate': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'IssuePlace': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nhập nơi ban hành'}),
            'PageCount': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Nhập số trang'}),
        }
        labels = {
            'Symbol': 'Số/Ký hiệu Văn bản',
            'IssuedDate': 'Ngày ban hành',
            'IssuePlace': 'Nơi ban hành',
            'PageCount': 'Số trang',
            'File': 'File Chính thức (PDF/DOCX)',
        }

class DocumentOutUpdateForm(forms.ModelForm):
    class Meta:
        model = DocumentOut
        fields = [
            'Abstract',  # Trích yếu
            'IssuedDate',
            'DocumentType',
            'Signer',

            # TÊN TRƯỜNG ĐÃ ĐƯỢC CHỈNH SỬA CHÍNH XÁC THEO models.py:
            'IncomingNumber',  # Số đến
            'PageCount',  # Số trang
            'Urgency',
            'ExpiredDate',  # Ngày hết hiệu lực
            'Receiver',  # Người nhận (Cơ quan ban hành)
            'IssuePlace',  # Nơi ban hành
            'Summary',  # Nội dung
            'File',  # File đính kèm
        ]
        widgets = {
            'Abstract': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'IssuedDate': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'DocumentType': forms.Select(attrs={'class': 'form-select'}),
            'Signer': forms.TextInput(attrs={'class': 'form-control'}),

            # WIDGETS ĐÃ ĐỔI TÊN THEO TÊN CHÍNH XÁC TỪ MODELS.PY
            'IncomingNumber': forms.NumberInput(attrs={'class': 'form-control'}),
            'PageCount': forms.NumberInput(attrs={'class': 'form-control'}),
            'Urgency': forms.Select(attrs={'class': 'form-select'}),
            'ExpiredDate': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'Receiver': forms.TextInput(attrs={'class': 'form-control'}),
            'IssuePlace': forms.TextInput(attrs={'class': 'form-control'}),
            'Summary': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'File': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

class DocumentTransferOutForm(forms.ModelForm):
    class Meta:
        model = DocumentTransferOut
        fields = ['note', 'File']
        widgets = {
            'note': forms.Textarea(
                attrs={
                    'rows': 3,
                    'class': 'form-control',
                    'placeholder': 'Nhập nội dung xử lý văn bản đi...'
                }
            ),
            'File': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }


class DocumentOutForm(forms.ModelForm):
    class Meta:
        model = DocumentOut
        fields = "__all__"
        exclude = ('Status3','Symbol', 'current_processor')  # ⚠️ Chắc chắn Status được viết hoa chữ 'S' nếu đây là tên trường đúng
        labels = {
            'DocumentType': 'Loại văn bản',}
        widgets = {
            'DocumentType': forms.Select(attrs={'class': 'form-select'}),
            'Urgency': forms.Select(attrs={'class': 'form-select'}),
            'IssuedDate': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'ExpiredDate': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'Sender': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Người gửi'}),
            'Receiver_unit': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nơi tiếp nhận'}),
            'Abstract': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Trích yếu nội dung...'}),
            'Summary': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Nhập nội dung...'}),
            'Signer': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Người ký duyệt'}),
            'PageCount': forms.NumberInput(attrs={'class': 'form-control'}),
            'IncomingNumber': forms.NumberInput(attrs={'class': 'form-control'}),
            # ⚠️ Loại bỏ widget cho 'Status' vì nó đã được exclude
            # 'Status': forms.Select(attrs={'class': 'form-select-status-custom'}),
            'File': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }

class DocumentReplyOutForm(forms.ModelForm):
    class Meta:
        model = DocumentReplyOut
        # Giả định model DocumentReplyOut có các trường 'content' và 'File'
        fields = ['content', 'File']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Nhập nội dung phản hồi/xử lý...'
            }),
            'File': forms.FileInput(attrs={'class': 'form-control'}),
        }
        labels = {
            'content': 'Nội dung phản hồi',
            'File': 'Tệp đính kèm',
        }
# Văn bản nội bộ
class VanBanNoiBoForm(forms.ModelForm):

    class Meta:
        model = VanBanNoiBo

        # Chỉ chứa các trường cần thiết, loại bỏ linh_vuc và loai_van_ban
        fields = (
            'trich_yeu',
            'so_hieu',
            'phong_ban_ban_hanh',
            'phong_ban_nhan',
            'noi_luu_ban_chinh',
            'nguoi_ky_van_ban',
            'cap_do',
            'file_dinh_kem',
        )

        widgets = {
            'trich_yeu': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Nhập tóm tắt nội dung văn bản'}),

            'so_hieu': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nhập số hiệu'}),
            'phong_ban_ban_hanh': forms.Select(
                attrs={'class': 'form-select', 'placeholder': 'Nhập phòng ban ban hành'}),

            'phong_ban_nhan': forms.Select(
                attrs={'class': 'form-select', 'placeholder': 'Nhập phòng ban nhận'}),

            'noi_luu_ban_chinh': forms.Select(
                attrs={'class': 'form-select', 'placeholder': 'Nhập nơi lưu bản chính'}),
            'nguoi_ky_van_ban': forms.Select(attrs={'class': 'form-select', 'placeholder': 'Nhập tên người ký'}),

            'cap_do': forms.Select(attrs={'class': 'form-select'}),

            # Cần đảm bảo widget cho file_dinh_kem (FileField) cũng được định nghĩa đúng
            # 'file_dinh_kem': forms.FileInput(attrs={'class': 'form-control'}),
        }

        # Đảm bảo các labels hiển thị đúng
        labels = {
            'trich_yeu': 'Trích yếu (*)',
            'phong_ban_nhan': 'Nơi nhận văn bản (*)',
            'nguoi_ky_van_ban': 'Người ký văn bản (*)',
            'cap_do': 'Cấp độ (*)',
            'file_dinh_kem': 'Văn bản đính kèm (*)',
        }


class InternalTransferForm(forms.Form):
    """Form dùng để chọn người nhận cho văn bản nội bộ và nội dung xử lý."""

    # Thêm constructor để nhận người dùng hiện tại
    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)

        # --- LOGIC LOẠI TRỪ NGƯỜI GỬI ---
        base_queryset = UserProfile.objects.all().order_by('last_name', 'first_name')
        filtered_queryset = base_queryset

        if user and user.is_authenticated:
            try:
                # Lấy UserProfile của người dùng hiện tại
                # Giả định UserProfile có liên kết one-to-one hoặc foreign key đến User
                sender_profile = user.userprofile

                # Loại trừ UserProfile của người gửi khỏi danh sách bằng cách dùng PK
                filtered_queryset = base_queryset.exclude(pk=sender_profile.pk)
            except UserProfile.DoesNotExist:
                # Nếu không tìm thấy UserProfile, dùng danh sách đầy đủ (hoặc danh sách rỗng nếu cần)
                pass
            except AttributeError:
                # Xử lý trường hợp user không có thuộc tính userprofile (ví dụ: cần thêm related_name)
                pass

        # Gán queryset đã lọc cho trường nguoi_nhan
        self.fields['nguoi_nhan'] = forms.ModelMultipleChoiceField(
            queryset=filtered_queryset,  # SỬ DỤNG QUERYSET ĐÃ LỌC
            widget=forms.CheckboxSelectMultiple,
            label="Chọn người nhận xử lý",
        )
        # --- KẾT THÚC LOGIC LOẠI TRỪ ---

        # Định nghĩa lại các trường khác (vì chúng ta đã ghi đè __init__)
        self.fields['note'] = forms.CharField(
            label="Nội dung xử lý",
            widget=forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            required=True
        )
        self.fields['file'] = forms.FileField(
            label="Bổ sung thêm file:",
            required=False,
            widget=forms.ClearableFileInput(attrs={'class': 'form-control'})
        )
        self.fields['han_xu_ly'] = forms.DateField(
            widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            required=False,
            label="Hạn xử lý (nếu có)"
        )


class CapSoVanBanForm(forms.ModelForm):
    # Định nghĩa các trường cần thiết cho việc cấp số
    #so_hieu = forms.CharField(label="Số ký hiệu", max_length=50, required=True)
    # Nếu bạn có trường ngày ban hành, bạn có thể thêm vào đây:
    # ngay_ban_hanh = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))

    class Meta:
        model = VanBanNoiBo
        # Chỉ bao gồm các trường mà Văn thư cần chỉnh sửa
        fields = ['so_hieu', 'nguoi_ky_van_ban']
        # Tùy chọn: Bạn có thể cần thêm các trường khác như nơi nhận, nơi lưu... nếu Văn thư được phép sửa.
        widgets = {
            'so_hieu': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nhập Số ký hiệu'}),
            'nguoi_ky_van_ban': forms.Select(attrs={'class': 'form-select', 'placeholder': 'Nhập tên người ký'}),
        }

        labels = {
            'so_hieu': 'Số ký hiệu (*)',
            'nguoi_ky_van_ban': 'Người ký văn bản (*)',
        }

