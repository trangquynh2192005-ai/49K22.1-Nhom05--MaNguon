from django.shortcuts import render, get_object_or_404, redirect, reverse
from .models import DocumentIncome, DocumentOut, DocumentType, Employee, DocumentTransferIncome, \
    DocumentReplyIncome, CATEGORY_CHOICES, URGENCY_CHOICES, STATUS_CHOICES, \
    Department, DocumentTransferOut, UserProfile, VanBanNoiBo, VanBanXuLy, DocumentTransferInternal, DocumentReplyOut
from django.contrib import messages
from django.db.models import Q, Count
from django.contrib.auth.decorators import login_required, user_passes_test,  permission_required
from .forms import DocumentIncomeForm, DocumentTransferIncomeForm, DocumentReplyIncomeForm, DocumentTransferOutForm, DocumentOutForm, DocumentTypeForm,  TraLaiVanThuForm, CapSoVanBanForm, DepartmentForm, EmployeeForm, UserUpdateForm, UserProfileUpdateForm, VanBanNoiBoForm, InternalTransferForm, DocumentOutUpdateForm, DocumentReplyOutForm
from django.http import JsonResponse
from django.urls import reverse
from urllib.parse import urlencode
from datetime import date, timedelta, datetime
from django.db import transaction
from django.utils import timezone
from django.db import IntegrityError
from django.core.paginator import Paginator
from django import forms
from django.db.models.functions import ExtractMonth
from django.views.decorators.http import require_POST # Import mới!
from django.shortcuts import get_object_or_404, redirect
# Đăng nhập
def login(request):
  return render(request, 'login.html')



# Trang chủ
def vanthu_home(request):
    from datetime import date, timedelta
    today = date.today()
    # Văn bản Đến hạn trong 7 ngày tới
    seven_days_later = today + timedelta(days=7)

    # 1. Định nghĩa các giá trị thực tế (VALUE)
    VALUE_CHUA_XULY = 'Chưa xử lý'
    VALUE_DANG_XULY = 'Đang xử lý'
    VALUE_DA_XULY = 'Đã xử lý'  # Sẽ được dùng để đếm 'VB lãnh đạo trả lại'

    # Định nghĩa giá trị cho Văn bản Nội bộ
    VB_NOIBO_CHO_CAP_SO = 'cho_cap_so'  # Dùng cho "Chưa xem" của Văn thư
    VB_NOIBO_TRA_LAI = 'tra_lai'
    # 2. Đếm các trạng thái chính
    # Đếm cho ô 'Chưa xử lý'
    vanban_chua_xuly_count = DocumentIncome.objects.filter(status=VALUE_CHUA_XULY).count()

    # Đếm cho ô 'Đang xử lý'
    vanban_dang_xuly_count = DocumentIncome.objects.filter(status=VALUE_DANG_XULY).count()

    # Đếm cho ô 'VB đã xử lý' (Theo yêu cầu: đếm các văn bản có status='Đã xử lý')
    vanban_da_xuly_count = DocumentIncome.objects.filter(status=VALUE_DA_XULY).count()

    # 3. Đếm Văn bản QUÁ HẠN và ĐẾN HẠN
    # Chúng ta chỉ tính các văn bản chưa được hoàn thành (Chưa xử lý & Đang xử lý)
    trang_thai_chua_hoan_tat = [VALUE_CHUA_XULY, VALUE_DANG_XULY]

    vanban_quahan_count = DocumentIncome.objects.filter(
        status__in=trang_thai_chua_hoan_tat,
        ReplyDate__lt=today
    ).count()

    vanban_denhan_count = DocumentIncome.objects.filter(
        status__in=trang_thai_chua_hoan_tat,
        ReplyDate__gte=today,
        ReplyDate__lte=seven_days_later
    ).count()

    is_van_thu = False
    if request.user.is_authenticated:
        # Cách 1: Kiểm tra người dùng có thuộc Group 'VanThu' không (Cách phổ biến & linh hoạt)
        try:
            is_van_thu = request.user.groups.filter(name='Văn thư').exists()
        except Exception:
            # Xử lý nếu người dùng chưa có Group, hoặc không tìm thấy Group
            pass
    # Đếm số liệu Văn bản Nội bộ
        # 'Chưa xem': Văn bản đang chờ Văn thư cấp số (gửi hôm nay)
        vbnb_chua_xem_count = VanBanNoiBo.objects.filter(
            trang_thai=VB_NOIBO_CHO_CAP_SO,
            ngay_gui__date=today  # Ngày được gửi phải là hôm nay
        ).count()

        # 'Chờ cấp số': KHÔNG CÓ (theo yêu cầu)

        # 'Trả lại': Các văn bản đã bị Văn thư xử lý (trạng thái 'tra_lai') được gửi hôm nay.
        # Trong trường hợp Văn thư chỉ quan tâm đến các văn bản được gửi đi hôm nay mà có trạng thái 'tra_lai'
        vbnb_tra_lai_count = VanBanNoiBo.objects.filter(
            trang_thai=VB_NOIBO_TRA_LAI,
            ngay_gui__date=today
        ).count()
    vanban_di_hom_nay = DocumentOut.objects.filter(IssuedDate=today)
    vb_di_cho_xuly_count = vanban_di_hom_nay.filter(Status3='Chờ xử lý').count()
    vb_di_da_xuly_count = vanban_di_hom_nay.filter(Status3='Đã xử lý').count()
    vb_di_da_duyet_count = vanban_di_hom_nay.filter(Status3='Đã duyệt').count()
    vb_di_cap_so_count = vanban_di_hom_nay.filter(Status3='Đã phát hành').count() #Giống đã phát hành
    # 4. Đóng gói dữ liệu để truyền ra Template
    context = {
        'chua_xuly': vanban_chua_xuly_count,
        'dang_xuly': vanban_dang_xuly_count,
        'da_xuly': vanban_da_xuly_count,  # Gán số lượng 'Đã xử lý' vào biến này
        'den_han': vanban_denhan_count,
        'qua_han': vanban_quahan_count,
        # Nếu có các ô khác (VB đi, VB nội bộ), bạn cần thêm logic đếm tương ứng ở đây
        'is_van_thu_role': is_van_thu,
        'vbnb_chua_xem': vbnb_chua_xem_count,
        'vbnb_tra_lai': vbnb_tra_lai_count,
        'vb_di_cho_xuly': vb_di_cho_xuly_count,
        'vb_di_da_xuly': vb_di_da_xuly_count,
        'vb_di_da_duyet': vb_di_da_duyet_count,
        # 🚨 Đổi tên biến: Gán số liệu 'Đã phát hành' vào biến 'vb_di_cap_so'
        'vb_di_cap_so': vb_di_cap_so_count,
    }
    return render(request, 'trangchu/vanthu_home.html', context)


def truongphong_home(request):
    from datetime import date, timedelta
    today = date.today()
    seven_days_later = today + timedelta(days=7)
    # Lấy UserProfile
    try:
        current_user_profile = request.user.userprofile
    except Exception:
        # Xử lý nếu không có UserProfile
        current_user_profile = None
    # 1. Định nghĩa các giá trị thực tế (VALUE)
    VALUE_CHUA_XULY = 'Chưa xử lý'
    VALUE_DANG_XULY = 'Đang xử lý'

    # Định nghĩa giá trị cho Văn bản Nội bộ
    VB_NOIBO_CHUA_XEM = 'chua_xem'
    VB_NOIBO_CHO_CAP_SO = 'cho_cap_so'
    VB_NOIBO_TRA_LAI = 'tra_lai'
    # 2. Đếm các trạng thái chính

    # Đếm cho ô 'Chưa xử lý' (VB đến)
    vanban_chua_xuly_count = DocumentIncome.objects.filter(status=VALUE_CHUA_XULY).count()

    # Đếm cho ô 'Đang xử lý' (VB đến) - Giữ nguyên
    vanban_dang_xuly_count = DocumentIncome.objects.filter(status=VALUE_DANG_XULY).count()

    # 🚨 Đếm cho ô 'Chờ duyệt' (VB đến) - Gán số lượng 'Đang xử lý' vào đây
    # Trên giao diện BGD, ô 'Chờ duyệt' sẽ hiển thị số lượng 'Đang xử lý'
    vanban_choduyet_count = vanban_dang_xuly_count

    # 3. Đếm Văn bản QUÁ HẠN và ĐẾN HẠN
    # Vẫn tính trên các trạng thái chưa hoàn thành: Chưa xử lý & Đang xử lý
    trang_thai_chua_hoan_tat = [VALUE_CHUA_XULY, VALUE_DANG_XULY]

    vanban_quahan_count = DocumentIncome.objects.filter(
        status__in=trang_thai_chua_hoan_tat,
        ReplyDate__lt=today
    ).count()

    vanban_denhan_count = DocumentIncome.objects.filter(
        status__in=trang_thai_chua_hoan_tat,
        ReplyDate__gte=today,
        ReplyDate__lte=seven_days_later
    ).count()
    # 'Chưa xem': VB được giao cho user hôm nay và chưa xem
    vbnb_chua_xem_count = 0
    if current_user_profile:
        vbnb_chua_xem_count = VanBanXuLy.objects.filter(
            nguoi_nhan=current_user_profile,
            trang_thai_xu_ly=VB_NOIBO_CHUA_XEM,
            ngay_nhan__date=today
        ).count()

    # 'Chờ cấp số': VB do user gửi hôm nay và đang chờ cấp số
    vbnb_cho_cap_so_count = VanBanNoiBo.objects.filter(
        nguoi_gui=request.user,
        trang_thai=VB_NOIBO_CHO_CAP_SO,
        ngay_gui__date=today
    ).count()

    # 'Trả lại': VB do user gửi hôm nay và đã bị trả lại
    vbnb_tra_lai_count = VanBanNoiBo.objects.filter(
        nguoi_gui=request.user,
        trang_thai=VB_NOIBO_TRA_LAI,
        ngay_gui__date=today
    ).count()
    vanban_di_hom_nay = DocumentOut.objects.filter(IssuedDate=today)
    vb_di_cho_xuly_count = vanban_di_hom_nay.filter(Status3='Chờ xử lý').count()
    vb_di_da_xuly_count = vanban_di_hom_nay.filter(Status3='Đã xử lý').count()
    vb_di_da_duyet_count = vanban_di_hom_nay.filter(Status3='Đã duyệt').count()
    vb_di_da_phat_hanh_count = vanban_di_hom_nay.filter(Status3='Đã phát hành').count()
    context = {
        'chua_xuly': vanban_chua_xuly_count,
        'dang_xuly': vanban_dang_xuly_count,
        'den_han': vanban_denhan_count,
        'qua_han': vanban_quahan_count,
        # 🚨 Đổi tên biến: Thay 'tra_lai' (của Văn thư) bằng 'cho_duyet' (của Ban Giám Đốc)
        'cho_duyet': vanban_choduyet_count,
        # Bổ sung Văn bản Nội bộ
        'vbnb_chua_xem': vbnb_chua_xem_count,
        'vbnb_cho_cap_so': vbnb_cho_cap_so_count,
        'vbnb_tra_lai': vbnb_tra_lai_count,
        'vb_di_cho_xuly': vb_di_cho_xuly_count,
        'vb_di_da_xuly': vb_di_da_xuly_count,
        'vb_di_da_duyet': vb_di_da_duyet_count,
        'vb_di_da_phat_hanh': vb_di_da_phat_hanh_count,
    }


    return render(request, 'trangchu/truongphong_home.html')


def bangiamdoc_home(request):
    # Đảm bảo đã import: from datetime import date, timedelta
    from datetime import date, timedelta
    today = date.today()
    seven_days_later = today + timedelta(days=7)

    try:
        current_user_profile = request.user.userprofile
    except Exception:
        current_user_profile = None

    # Các biến đếm VBNB (Cần chạy lại logic đếm VBNB)
    VB_NOIBO_CHUA_XEM = 'chua_xem'
    VB_NOIBO_CHO_CAP_SO = 'cho_cap_so'
    VB_NOIBO_TRA_LAI = 'tra_lai'
    # 1. Định nghĩa các giá trị thực tế (VALUE)
    # Giữ nguyên các giá trị đã xác nhận (Chưa xử lý, Đang xử lý, Đã xử lý)
    VALUE_CHUA_XULY = 'Chưa xử lý'
    VALUE_DANG_XULY = 'Đang xử lý'
    # VALUE_DA_XULY không cần dùng ở đây, nhưng có thể giữ nếu cần cho logic khác

    # 2. Đếm các trạng thái chính

    # Đếm cho ô 'Chưa xử lý' (VB đến)
    vanban_chua_xuly_count = DocumentIncome.objects.filter(status=VALUE_CHUA_XULY).count()

    # Đếm cho ô 'Đang xử lý' (VB đến) - Giữ nguyên
    vanban_dang_xuly_count = DocumentIncome.objects.filter(status=VALUE_DANG_XULY).count()

    # 🚨 Đếm cho ô 'Chờ duyệt' (VB đến) - Gán số lượng 'Đang xử lý' vào đây
    # Trên giao diện BGD, ô 'Chờ duyệt' sẽ hiển thị số lượng 'Đang xử lý'
    vanban_choduyet_count = vanban_dang_xuly_count

    # 3. Đếm Văn bản QUÁ HẠN và ĐẾN HẠN
    # Vẫn tính trên các trạng thái chưa hoàn thành: Chưa xử lý & Đang xử lý
    trang_thai_chua_hoan_tat = [VALUE_CHUA_XULY, VALUE_DANG_XULY]

    vanban_quahan_count = DocumentIncome.objects.filter(
        status__in=trang_thai_chua_hoan_tat,
        ReplyDate__lt=today
    ).count()

    vanban_denhan_count = DocumentIncome.objects.filter(
        status__in=trang_thai_chua_hoan_tat,
        ReplyDate__gte=today,
        ReplyDate__lte=seven_days_later
    ).count()
    #Đếm VBNB
    vbnb_chua_xem_count = 0
    if current_user_profile:
        vbnb_chua_xem_count = VanBanXuLy.objects.filter(
            nguoi_nhan=current_user_profile,
            trang_thai_xu_ly=VB_NOIBO_CHUA_XEM,
            ngay_nhan__date=today
        ).count()

    vbnb_cho_cap_so_count = VanBanNoiBo.objects.filter(
        nguoi_gui=request.user,
        trang_thai=VB_NOIBO_CHO_CAP_SO,
        ngay_gui__date=today
    ).count()

    vbnb_tra_lai_count = VanBanNoiBo.objects.filter(
        nguoi_gui=request.user,
        trang_thai=VB_NOIBO_TRA_LAI,
        ngay_gui__date=today
    ).count()
    context = {
        'chua_xuly': vanban_chua_xuly_count,
        'dang_xuly': vanban_dang_xuly_count,
        'den_han': vanban_denhan_count,
        'qua_han': vanban_quahan_count,
        # Đổi tên biến: Thay 'tra_lai' (của Văn thư) bằng 'cho_duyet' (của Ban Giám Đốc)
'cho_duyet': vanban_choduyet_count,
        'vbnb_chua_xem': vbnb_chua_xem_count,
        'vbnb_cho_cap_so': vbnb_cho_cap_so_count,
        'vbnb_tra_lai': vbnb_tra_lai_count,
    }


    return render(request, 'trangchu/bangiamdoc_home.html', context)


def nhanvien_home(request):
    today = date.today()
    seven_days_later = today + timedelta(days=7)

    # 1. Lấy thông tin UserProfile hiện tại
    # Truy cập UserProfile qua mối quan hệ OneToOne với request.user
    try:
        current_user_profile = request.user.userprofile
    except UserProfile.DoesNotExist:
        # Xử lý trường hợp người dùng không có UserProfile (rất hiếm nếu cấu hình đúng)
        return render(request, 'nhanvien_home.html', {})

    # 2. Định nghĩa các giá trị thực tế (VALUE)
    VALUE_CHUA_XULY = 'Chưa xử lý'
    VALUE_DANG_XULY = 'Đang xử lý'
    trang_thai_chua_hoan_tat = [VALUE_CHUA_XULY, VALUE_DANG_XULY]
    # Định nghĩa giá trị cho Văn bản Nội bộ
    VB_NOIBO_CHUA_XEM = 'chua_xem'
    VB_NOIBO_CHO_CAP_SO = 'cho_cap_so'
    VB_NOIBO_TRA_LAI = 'tra_lai'

    # 3. Lọc cơ sở chung: Chỉ lấy văn bản GIAO CHO NGƯỜI DÙNG HIỆN TẠI
    # LỌC THEO TRƯỜNG LEADER TRONG DOCUMENTINCOME
    vanban_duoc_giao = DocumentIncome.objects.filter(Leader=current_user_profile)

    # 4. Đếm các trạng thái chính
    vanban_chua_xuly_count = vanban_duoc_giao.filter(status=VALUE_CHUA_XULY).count()
    vanban_dang_xuly_count = vanban_duoc_giao.filter(status=VALUE_DANG_XULY).count()

    # 5. Đếm Văn bản QUÁ HẠN và ĐẾN HẠN
    vanban_quahan_count = vanban_duoc_giao.filter(
        status__in=trang_thai_chua_hoan_tat,
        ReplyDate__lt=today
    ).count()

    vanban_denhan_count = vanban_duoc_giao.filter(
        status__in=trang_thai_chua_hoan_tat,
        ReplyDate__gte=today,
        ReplyDate__lte=seven_days_later
    ).count()
    # 6. Đếm số liệu Văn bản Nội bộ (Cho Nhân viên)

    # 'Chưa xem': VB được giao cho user hôm nay và chưa xem
    vbnb_chua_xem_count = VanBanXuLy.objects.filter(
        nguoi_nhan=current_user_profile,
        trang_thai_xu_ly=VB_NOIBO_CHUA_XEM,
        ngay_nhan__date=today
    ).count()

    # 'Chờ cấp số': VB do user gửi hôm nay và đang chờ cấp số
    vbnb_cho_cap_so_count = VanBanNoiBo.objects.filter(
        nguoi_gui=request.user,  # VanBanNoiBo sử dụng User
        trang_thai=VB_NOIBO_CHO_CAP_SO,
        ngay_gui__date=today
    ).count()

    # 'Trả lại': VB do user gửi hôm nay và đã bị trả lại
    vbnb_tra_lai_count = VanBanNoiBo.objects.filter(
        nguoi_gui=request.user,  # VanBanNoiBo sử dụng User
        trang_thai=VB_NOIBO_TRA_LAI,
        ngay_gui__date=today
    ).count()

    vanban_di_hom_nay = DocumentOut.objects.filter(IssuedDate=today)
    # Đếm Văn bản đi
    vb_di_cho_xuly_count = vanban_di_hom_nay.filter(Status3='Chờ xử lý').count()
    vb_di_da_xuly_count = vanban_di_hom_nay.filter(Status3='Đã xử lý').count()
    vb_di_da_duyet_count = vanban_di_hom_nay.filter(Status3='Đã duyệt').count()
    vb_di_da_phat_hanh_count = vanban_di_hom_nay.filter(Status3='Đã phát hành').count()
    # 6. Đóng gói dữ liệu để truyền ra Template
    context = {
        'chua_xuly': vanban_chua_xuly_count,
        'dang_xuly': vanban_dang_xuly_count,
        'den_han': vanban_denhan_count,
        'qua_han': vanban_quahan_count,
        'vbnb_chua_xem': vbnb_chua_xem_count,
        'vbnb_cho_cap_so': vbnb_cho_cap_so_count,
        'vbnb_tra_lai': vbnb_tra_lai_count,
        'vb_di_cho_xuly': vb_di_cho_xuly_count,
        'vb_di_da_xuly': vb_di_da_xuly_count,
        'vb_di_da_duyet': vb_di_da_duyet_count,
        'vb_di_da_phat_hanh': vb_di_da_phat_hanh_count,
    }

    return render(request, 'trangchu/nhanvien_home.html', context)


def role_based_redirect(request):
    """Chuyển hướng người dùng đến trang home dựa trên trường 'role' của họ."""

    # ⚠️ Giả sử trường 'role' có trong request.user
    if not request.user.is_authenticated:
        # Tùy chọn: Đảm bảo người dùng đã đăng nhập, dù LOGIN_REDIRECT_URL đã kiểm tra
        return redirect('login')

    role = request.user.userprofile.role

    if role == 'vanthu':
        return redirect(reverse('vanthu_home'))
    elif role == 'bangiamdoc':
        return redirect(reverse('bangiamdoc_home'))
    elif role == 'truongphong':
        return redirect(reverse('truongphong_home'))
    else:
        return redirect(reverse('nhanvien_home'))



# Thông tin nhân viên
# View này tương ứng với name='thongtinnhanvien' đã có trong urls.py
@login_required
def thongtinnhanvien(request):
   # Lấy đối tượng UserProfile liên kết với User đang đăng nhập
   profile = request.user.userprofile

   if request.method == 'POST':
       # Đối với các form có upload file (avatar, signature), phải truyền request.FILES
       u_form = UserUpdateForm(request.POST, instance=request.user)
       p_form = UserProfileUpdateForm(request.POST, request.FILES, instance=profile)

       if u_form.is_valid() and p_form.is_valid():
           u_form.save()
           p_form.save()
           messages.success(request, 'Thông tin cá nhân đã được cập nhật thành công!')
           # Chuyển hướng về chính trang đó để tránh POST lại form
           return redirect('thongtinnhanvien')
   else:
       # Nếu là request GET, khởi tạo form với dữ liệu hiện tại
       u_form = UserUpdateForm(instance=request.user)
       p_form = UserProfileUpdateForm(instance=profile)

   context = {
       'u_form': u_form,  # Form cho User (Họ tên, Email)
       'p_form': p_form,  # Form cho Profile (Địa chỉ, Điện thoại, v.v.)
   }

   return render(request, 'thongtinnhanvien.html', context)



# Quản lý
def them_phong_ban(request):
   message = ''
   if request.method == 'POST':
       form = DepartmentForm(request.POST)
       if form.is_valid():
           form.save()
           form = DepartmentForm()  # Reset form sau khi lưu
           message = 'Thêm phòng ban thành công!'
   else:
       form = DepartmentForm()
   departments = Department.objects.all().order_by('DepartmentID')
   return render(request, 'quanly/them_phong_ban.html', {
       'form': form,
       'departments': departments,
       'message': message
   })


def them_loai(request):
   message = ''
   if request.method == 'POST':
       form = DocumentTypeForm(request.POST)
       if form.is_valid():
           form.save()
           form = DocumentTypeForm()  # reset form
           message = 'Thêm loại văn bản thành công!'
   else:
       form = DocumentTypeForm()
   documenttypes = DocumentType.objects.all().order_by('DocumentTypeID')
   return render(request, 'quanly/them_loai.html', {
       'form': form,
       'documenttypes': documenttypes,
       'message': message,
   })


def them_nhan_vien(request):
   message = ''
   if request.method == 'POST':
       form = EmployeeForm(request.POST, request.FILES)
       if form.is_valid():
           form.save()
           form = EmployeeForm()
           message = 'Thêm nhân viên thành công!'
   else:
       form = EmployeeForm()
   employees = Employee.objects.all()
   return render(request, 'quanly/them_nhan_vien.html', {
       'form': form,
       'employees': employees,
       'message': message,
   })


# View để XÓA nhân viên
def delete_employee(request, pk):
   employee = get_object_or_404(Employee, pk=pk)
   if request.method == 'POST':
       employee.delete()
       return redirect('them_nhan_vien')
   return redirect('them_nhan_vien')


# View để SỬA nhân viên
def edit_employee(request, pk):
   employee = get_object_or_404(Employee, pk=pk)
   if request.method == 'POST':
       form = EmployeeForm(request.POST, request.FILES, instance=employee)
       if form.is_valid():
           form.save()
           # Điều hướng về trang danh sách hoặc trang thêm/sửa nhân viên
           return redirect('them_nhan_vien')
   else:
       form = EmployeeForm(instance=employee)

   return render(request, 'quanly/sua_nhan_vien.html',
                 {'form': form, 'employee': employee})

# Văn bản đến
@login_required
def document_income_list(request):
    user = request.user
    query = Q()

    # LỌC CƠ SỞ THEO VAI TRÒ NGƯỜI DÙNG ===

    is_van_thu = user.groups.filter(name='Văn thư').exists()

    # 1. Khởi tạo QuerySet cơ sở
    base_queryset = DocumentIncome.objects.all()

    if not is_van_thu:
        try:
            # 1. Lấy UserProfile của người dùng hiện tại
            current_profile = user.userprofile

            # 2. Xây dựng điều kiện lọc cho LÃNH ĐẠO (Leader)
            # Leader chỉ thấy các văn bản của họ (và không phải nháp)
            q_leader = Q(Leader=current_profile) & ~Q(status='Chưa xử lý')

            # 3. Xây dựng điều kiện lọc cho NGƯỜI NHẬN CHUYỂN GIAO (Receiver)
            # Lấy danh sách ID của các văn bản được chuyển giao tới người dùng
            document_ids_received = DocumentTransferIncome.objects.filter(
                receiver=current_profile
            ).values_list('document_id', flat=True)

            q_received = Q(pk__in=document_ids_received)

            # 4. KẾT HỢP điều kiện (Lãnh đạo HOẶC Người nhận chuyển giao)
            # Sử dụng .distinct() để loại bỏ các bản ghi trùng lặp
            base_queryset = DocumentIncome.objects.filter(q_leader | q_received).distinct()

        except AttributeError:
            # Xử lý trường hợp User không có UserProfile
            base_queryset = DocumentIncome.objects.none()
            messages.warning(request, "Tài khoản chưa được gán hồ sơ nhân viên.")

    # ÁP DỤNG CÁC LỌC TÌM KIẾM CỦA FORM LÊN base_queryset ===

    # Lấy các tham số lọc từ GET
    nd = request.GET.get('nd', '').strip()
    loaivanban = request.GET.get('loaivanban', '').strip()
    sokyhieu = request.GET.get('sokyhieu', '').strip()
    noibanhanh = request.GET.get('noibanhanh', '').strip()
    nguoikyduyet = request.GET.get('nguoikyduyet', '').strip()
    ngaybanhanh = request.GET.get('ngaybanhanh', '').strip()
    hantraloi = request.GET.get('hantraloi', '').strip()
    trangthai = request.GET.get('status', '').strip()
    dokhan = request.GET.get('dokhan', '').strip()

    is_filtered = False

    if loaivanban:
        query &= Q(DocumentType__DocumentTypeName__icontains=loaivanban)
        is_filtered = True
    if dokhan:
        query &= Q(Urgency__icontains=dokhan)
        is_filtered = True
    if nd:
        query &= Q(Summary__icontains=nd)
        is_filtered = True
    if sokyhieu:
        query &= Q(Symbol__icontains=sokyhieu)
        is_filtered = True

    if noibanhanh:
        query &= Q(IssuePlace__icontains=noibanhanh)
        is_filtered = True

    if nguoikyduyet:
        query &= Q(Signer__icontains=nguoikyduyet)
        is_filtered = True

    if ngaybanhanh:
        query &= Q(IssuedDate__gte=ngaybanhanh)
        is_filtered = True
    if hantraloi:
        query &= Q(ReplyDate__gte=hantraloi)
        is_filtered = True
    if trangthai:
        query &= Q(status__icontains=trangthai)
        is_filtered = True

    # Áp dụng query lên base_queryset đã được lọc theo quyền
    initial_documents_queryset = base_queryset.filter(query).order_by('-IssuedDate')

    if is_filtered:
        initial_documents = initial_documents_queryset
    else:
        # Giới hạn 20 văn bản đầu tiên nếu không có lọc
        initial_documents = initial_documents_queryset[:20]

    # Ghi đè trạng thái hiển thị cho người nhận ===
    # Chỉ áp dụng logic này cho người dùng KHÔNG phải Văn thư
    if not is_van_thu:
        try:
            current_profile = user.userprofile

            # 1. Lấy tất cả DocumentTransferIncome đang 'Đang xử lý' TỚI người dùng này
            # Lấy các DocumentIncomeID và trạng thái tương ứng
            active_transfers = DocumentTransferIncome.objects.filter(
                document__in=initial_documents,  # Chỉ lọc trong các document hiện tại
                receiver=current_profile,
                status='Đang xử lý'  # 'Đang xử lý'
            ).values('document_id', 'status')

            # Chuyển kết quả sang dictionary để tra cứu nhanh
            active_transfer_map = {
                t['document_id']: t['status']
                for t in active_transfers
            }

            # 2. Lặp qua danh sách văn bản và Ghi đè trạng thái hiển thị
            for doc in initial_documents:
                doc.display_status = doc.get_status_display()  # Lấy trạng thái gốc trước

                # CHỈ GHI ĐÈ NẾU TRẠNG THÁI GỐC KHÔNG PHẢI LÀ TRẠNG THÁI CUỐI CÙNG
                if doc.display_status not in ['Đã xử lý']:
                    if doc.pk in active_transfer_map:
                        if active_transfer_map[doc.pk] == 'Đang xử lý':
                            doc.display_status = 'Đang xử lý'
                else:
                    # Nếu không có chuyển giao đang chờ xử lý, dùng trạng thái gốc của DocumentIncome
                    doc.display_status = doc.get_status_display()

        except Exception:
            # Nếu không tìm thấy UserProfile hoặc lỗi, dùng trạng thái gốc
            for doc in initial_documents:
                doc.display_status = doc.get_status_display()
    else:
        # Đối với Văn thư, luôn dùng trạng thái gốc
        for doc in initial_documents:
            doc.display_status = doc.get_status_display()

    try:
        # ✅ FIX: Thay đổi đường dẫn truy vấn. Bỏ '__user__'
        unique_signer_names_raw = DocumentIncome.objects \
            .filter(Signer__isnull=False) \
            .values('Signer__first_name', 'Signer__last_name') \
            .distinct()

        signers = set()
        for item in unique_signer_names_raw:
            # Lấy và kết hợp Họ và Tên theo đường dẫn mới
            last_name = item.get('Signer__last_name') or ''
            first_name = item.get('Signer__first_name') or ''
            full_name = f"{last_name} {first_name}".strip()

            if full_name:
                signers.add(full_name)

        # Chuyển kết quả sang list và sắp xếp
        signers = sorted(list(signers))
    except Exception as e:
        import logging
        logging.error(f"Lỗi khi truy vấn signers: {e}")
        signers = []

    document_types = DocumentType.objects.all()

    context = {
        'documents': initial_documents,
        'filters': {
            'loaivanban': loaivanban,
            'nd': nd,
            'sokyhieu': sokyhieu,
            'noibanhanh': noibanhanh,
            'nguoikyduyet': nguoikyduyet,
            'ngaybanhanh': ngaybanhanh,
            'hantraloi': hantraloi,
            'dokhan': dokhan,
            'status': trangthai,
        },
        'document_types': document_types,
        'urgency_choices': URGENCY_CHOICES,
        'status_choices': STATUS_CHOICES,
        'signers': signers,
    }
    return render(request, 'vanbanden/document_income_list.html', context)


@login_required
def get_filtered_documents(request):
    user = request.user
    query = Q()
    status_filter = request.GET.get('status', 'Tất cả')

    # LỌC CƠ SỞ THEO VAI TRÒ NGƯỜI DÙNG VÀ LOẠI BỎ NHÁP (Giữ nguyên) ===

    is_van_thu = user.groups.filter(name='Văn thư').exists()

    if is_van_thu:
        # Nếu là Văn thư, lấy tất cả
        documents_queryset = DocumentIncome.objects.all()
        current_profile = None
    else:
        # Nếu KHÔNG là Văn thư, áp dụng logic lọc kết hợp
        try:
            current_profile = user.userprofile

            # Lọc theo Leader VÀ loại trừ Nháp
            q_leader = Q(Leader=current_profile) & ~Q(status='Chưa xử lý')  # Sử dụng hằng số DRAFT_STATUS

            # Lọc theo Receiver
            document_ids_received = DocumentTransferIncome.objects.filter(
                receiver=current_profile
            ).values_list('document_id', flat=True)
            q_received = Q(pk__in=document_ids_received)

            # Kết hợp Leader HOẶC Receiver
            documents_queryset = DocumentIncome.objects.filter(q_leader | q_received).distinct()

        except AttributeError:
            documents_queryset = DocumentIncome.objects.none()
            current_profile = None

    # XÁC ĐỊNH CÁC VĂN BẢN BỊ GHI ĐÈ TRẠNG THÁI ('Đang xử lý') ===

    document_ids_pending_transfer = set()
    if current_profile and not is_van_thu:
        # Lấy TẤT CẢ ID văn bản mà người dùng này đang là người nhận và đang chờ xử lý
        document_ids_pending_transfer = DocumentTransferIncome.objects.filter(
            document__in=documents_queryset,
            receiver=current_profile,
            status='Đang xử lý'
        ).values_list('document_id', flat=True)
        document_ids_pending_transfer = set(document_ids_pending_transfer)

    # ÁP DỤNG CÁC LỌC TÌM KIẾM CỦA FORM VÀ STATUS TAB (Giữ nguyên) ===

    nd = request.GET.get('nd', '').strip()
    loaivanban = request.GET.get('loaivanban', '').strip()
    sokyhieu = request.GET.get('sokyhieu', '').strip()
    noibanhanh = request.GET.get('noibanhanh', '').strip()
    nguoikyduyet = request.GET.get('nguoikyduyet', '').strip()
    ngaybanhanh = request.GET.get('ngaybanhanh', '').strip()
    hantraloi = request.GET.get('hantraloi', '').strip()
    dokhan = request.GET.get('dokhan', '').strip()

    if loaivanban:
        query &= Q(DocumentType__DocumentTypeName__icontains=loaivanban)
    if dokhan:
        query &= Q(Urgency__icontains=dokhan)
    if nd:
        query &= Q(Summary__icontains=nd)
    if sokyhieu:
        query &= Q(Symbol__icontains=sokyhieu)
    if noibanhanh:
        query &= Q(IssuePlace__icontains=noibanhanh)
    if nguoikyduyet:
        query &= (
                Q(Signer__user__first_name__icontains=nguoikyduyet) |
                Q(Signer__user__last_name__icontains=nguoikyduyet)
        )
    if ngaybanhanh:
        query &= Q(IssuedDate__gte=ngaybanhanh)
    if hantraloi:
        query &= Q(ReplyDate__gte=hantraloi)

    if status_filter != 'Tất cả':
        if status_filter == 'Đang xử lý':  # Người dùng chọn 'Đang xử lý'

            # Cần bao gồm: (1) Trạng thái cơ sở là 'Đang xử lý' HOẶC (2) Bị ghi đè thành 'Đang xử lý'
            q_base_pending = Q(status='Đang xử lý')
            q_override_pending = Q(pk__in=document_ids_pending_transfer)

            query &= (q_base_pending | q_override_pending)

        else:  # Người dùng chọn 'Đã xử lý', 'Chưa xử lý', v.v.

            # Cần bao gồm: (1) Trạng thái cơ sở khớp với bộ lọc AND (2) KHÔNG bị ghi đè thành 'Đang xử lý'
            q_base_match = Q(status=status_filter)

            # Loại trừ các văn bản đang trong quá trình chuyển giao 'Đang xử lý' của người dùng hiện tại
            q_not_overridden = ~Q(pk__in=document_ids_pending_transfer)

            query &= (q_base_match & q_not_overridden)

    # Lọc QuerySet dựa trên tất cả các điều kiện kết hợp
    documents = documents_queryset.filter(query).order_by('-IssuedDate')

    #GHI ĐÈ TRẠNG THÁI CHO NGƯỜI NHẬN (TRẢ VỀ JSON)
    active_transfer_map = {}
    if current_profile:
        # Lấy trạng thái chuyển giao Đang xử lý của người dùng hiện tại
        active_transfer_map = {
            t['document_id']: t['status']
            for t in DocumentTransferIncome.objects.filter(
                document__in=documents,
                receiver=current_profile,
                status='Đang xử lý'  # 'Đang xử lý'
            ).values('document_id', 'status')
        }

    # Chuẩn bị dữ liệu để trả về dưới dạng JSON
    data = []
    for doc in documents:
        # Truy cập an toàn các trường ForeignKey có thể là NULL

        # Người ký duyệt (Signer - UserProfile)
        signer_name = 'N/A'
        if doc.Signer:
            last = getattr(doc.Signer, 'last_name', '')
            first = getattr(doc.Signer, 'first_name', '')

            if last or first:
                full_name = f"{last or ''} {first or ''}".strip()
                signer_name = full_name
            else:
                # Dự phòng: Thử lại bằng __str__()
                signer_name = doc.Signer.__str__()

        # Lãnh đạo phê duyệt (Leader - UserProfile)
        leader_name = doc.Leader.__str__() if doc.Leader else 'N/A'

        # Loại văn bản (DocumentType)
        document_type_name = getattr(doc.DocumentType, 'DocumentTypeName', 'N/A')

        # Định dạng Ngày (Date objects) sang chuỗi an toàn cho JSON
        issued_date_str = doc.IssuedDate.strftime('%Y-%m-%d') if doc.IssuedDate else ''  # Format chuẩn yyyy-mm-dd
        reply_date_str = doc.ReplyDate.strftime('%Y-%m-%d') if doc.ReplyDate else ''

        # **Ghi đè trạng thái hiển thị**
        display_status = doc.get_status_display()  # Lấy trạng thái gốc

        # CHỈ GHI ĐÈ NẾU TRẠNG THÁI GỐC KHÔNG PHẢI LÀ TRẠNG THÁI CUỐI CÙNG
        if display_status not in ['Đã xử lý']:
            if doc.pk in active_transfer_map:
                if active_transfer_map[doc.pk] == 'Đang xử lý':
                    display_status = 'Đang xử lý'

        data.append({
            'DocumentIncomeID': doc.DocumentIncomeID,
            'Summary': doc.Summary,
            'IssuedDate': issued_date_str,
            'Leader': leader_name,
            'Urgency': doc.Urgency,
            'IssuePlace': doc.IssuePlace,
            'Symbol': doc.Symbol,
            'DocumentTypeName': document_type_name,
            'Signer': signer_name,
            'ReplyDate': reply_date_str,
            'status_display': display_status,
        })

    return JsonResponse(data, safe=False)


@login_required
def incoming_documents(request):
# 1. KIỂM TRA PHÂN QUYỀN (GIỮ NGUYÊN)
    if not request.user.groups.filter(name='Văn thư').exists():
        messages.error(request, 'Bạn không có quyền truy cập chức năng này.')
        return redirect('role_redirect')

# 2. XỬ LÝ LOGIC CHÍNH
    # Giả định DocumentType đã được import
    # Giả định CATEGORY_CHOICES đã được import
    # Giả định DocumentIncome đã được import
    document_types = DocumentType.objects.all()
    documents = DocumentIncome.objects.all().order_by('-DocumentIncomeID')[:10]

    if request.method == 'POST':
        # Giả định DocumentIncomeForm đã được import
        form = DocumentIncomeForm(request.POST, request.FILES)

        if form.is_valid():
            action = request.POST.get('action')  # Lấy hành động từ nút bấm
            new_document = form.save(commit=False)

            #  KHỞI TẠO BIẾN CHUYỂN HƯỚNG
            redirect_url = reverse('incoming_documents')  # Default

            #  XỬ LÝ HÀNH ĐỘNG
            if action == 'save_draft':  # Hành động "Thêm" (Lưu tạm/Chưa xử lý)
                # Gán trạng thái 'Chưa xử lý'
                new_document.status = 'Chưa xử lý'
                new_document.save()
                messages.success(request, 'Thêm văn bản đến thành công ')

                # CHUYỂN HƯỚNG ĐẾN TRANG VĂN BẢN 'Chưa xử lý'
                try:
                    redirect_url = reverse('draft_income_list')
                except Exception:
                    messages.warning(request, "Không tìm thấy URL 'draft_income_list', chuyển về trang thêm.")

            elif action == 'send_to_leader':  # Hành động "Chuyển lãnh đạo duyệt" (Đang xử lý)
            # 1. Gán trạng thái 'Đang xử lý'
                new_document.status = 'Đang xử lý'

            # 2. Lưu văn bản (Đảm bảo văn bản đã có Leader và Status chính xác)
                new_document.save()

            # 3. THỰC HIỆN LOGIC CHUYỂN XỬ LÝ/THÔNG BÁO:
                target_profile = new_document.Leader  # Lấy object UserProfile
                success_message = ''
                # ĐẢM BẢO target_profile TỒN TẠI TRƯỚC KHI TRUY CẬP THUỘC TÍNH
                if target_profile:
                    leader_name = target_profile.__str__()
                    success_message = f'Thêm văn bản đến thành công và đã chuyển cho lãnh đạo {leader_name} duyệt.'
                    messages.success(request, success_message)
                else:
                    success_message = 'Thêm văn bản thành công. Vui lòng kiểm tra lại trường Lãnh đạo phê duyệt vì đang để trống.'
                    messages.warning(request, success_message)

                # Chuyển hướng đến một trang danh sách chung hoặc 'Đang xử lý'
                redirect_urls = []
                try:
                    # a. Trang danh sách chung (lọc trạng thái Đang xử lý)
                    # Văn bản sẽ xuất hiện ở đây
                    query_params = urlencode({'status': 'Đang xử lý'})
                    url_1 = reverse('document_income_list') + f'?{query_params}'
                    redirect_urls.append(url_1)

                    # b. Trang duyệt văn bản (Tự động lọc VB chờ duyệt cho Leader)
                    # Văn bản sẽ xuất hiện ở đây
                    url_2 = reverse('duyet_van_ban_den')
                    redirect_urls.append(url_2)

                except Exception as e:
                    # Trả về lỗi JSON nếu URL không tồn tại
                    return JsonResponse({'success': False, 'message': f'Lỗi cấu hình URL: {e}'}, status=500)

                # TRẢ VỀ JSON RESPONSE (để JavaScript xử lý mở 2 tab)
                return JsonResponse({
                    'success': True,
                    'message': success_message, # <-- Đã được định nghĩa
                    'redirect_urls': redirect_urls
                })

            else:
                # Nếu không xác định hành động, mặc định lưu 'Chưa xử lý' và chuyển về trang danh sách nháp
                new_document.status = 'Chưa xử lý'
                new_document.save()
                messages.success(request, 'Thêm văn bản đến thành công ')
                try:
                    redirect_url = reverse('draft_income_list')
                except Exception:
                    messages.warning(request, "Không tìm thấy URL 'draft_income_list', chuyển về trang thêm.")

            return redirect(redirect_url)
        else:
            # Nếu form không hợp lệ, trả về lỗi JSON nếu là AJAX, nếu không thì render lại form
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                # Trả về lỗi form dưới dạng JSON
                return JsonResponse({'success': False, 'errors': form.errors, 'message': 'Dữ liệu form không hợp lệ.'},
                                    status=400)

            messages.error(request, 'Lỗi khi thêm văn bản. Vui lòng kiểm tra lại dữ liệu.')

    else:
        form = DocumentIncomeForm()

    return render(request, 'vanbanden/incoming.html', {
        'document_types': document_types,
        'documents': documents,
        'form': form,
        'category_choices': CATEGORY_CHOICES,
    })


@login_required
def draft_income_list(request):
    """
    View dedicated cho danh sách Văn bản đến có trạng thái 'Chưa xử lý'.
    """
# 1. KIỂM TRA PHÂN QUYỀN
    if not request.user.groups.filter(name='Văn thư').exists():
        messages.error(request, 'Bạn không có quyền truy cập chức năng này.')
        return redirect('role_redirect')

# 2. LỌC VĂN BẢN (chỉ lấy trạng thái 'Chưa xử lý')
    documents = DocumentIncome.objects.filter(status='Chưa xử lý').order_by('-DocumentIncomeID')

    return render(request, 'vanbanden/draft_income_list.html', {
        'documents': documents,
    })


@login_required
def draft_income_detail(request, pk):
    """
    Hiển thị và xử lý chỉnh sửa một bản nháp cụ thể.
    """
    # Lấy bản nháp có trạng thái DRAFT_STATUS ('Chưa xử lý')
    # Giả định get_object_or_404 đã được import
    draft = get_object_or_404(DocumentIncome, pk=pk, status='Chưa xử lý')
    form = None
    if request.method == 'POST':
        # Giả định DocumentIncomeForm đã được import
        form = DocumentIncomeForm(request.POST, request.FILES, instance=draft)
        if form.is_valid():
            action_type = request.POST.get('action')
            document = form.save(commit=False)

            if action_type == 'publish':  # Hành động "Chuyển lãnh đạo duyệt"
                # Gán trạng thái PENDING_APPROVAL_STATUS ('Đang xử lý')
                document.status = 'Đang xử lý'
                document.save()

                # Dùng Leader để xác định người duyệt
                target_profile = document.Leader
                # LẤY TÊN CHUẨN TỪ USERPROFILE
                leader_name = target_profile.__str__() if target_profile else 'Lãnh đạo'

                messages.success(request, f"Văn bản '{document.Symbol}' đã được Chuyển cho '{leader_name}' duyệt!")

                # Chuyển hướng về trang danh sách chung
                return redirect('document_income_list')

            elif action_type == 'save_draft':  # Hành động "Cập nhật" (Lưu tạm)
                # Đảm bảo vẫn là DRAFT_STATUS ('Chưa xử lý') sau khi cập nhật
                document.status = 'Chưa xử lý'
                document.save()
                messages.success(request, "Bản lưu tạm đã được cập nhật thành công!")
                return redirect('draft_income_list')

            else:
                # Mặc định là lưu 'Chưa xử lý' nếu không xác định được action
                document.status = 'Chưa xử lý'
                document.save()
                messages.success(request, "Bản lưu tạm đã được cập nhật thành công!")
                return redirect('draft_income_list')
        else:
            messages.error(request, "Vui lòng kiểm tra lại thông tin. Có lỗi xảy ra!")
    else:
        form = DocumentIncomeForm(instance=draft)

    context = {
        'draft': draft,
        'form': form,
        'document_types': DocumentType.objects.all(),
        'urgency_choices': URGENCY_CHOICES,
        'category_choices': CATEGORY_CHOICES,
    }
    return render(request, 'vanbanden/draft_income_detail.html', context)


@login_required
def publish_draft_income(request, pk):
    """
    Phát hành nhanh một bản nháp mà không cần qua trang chỉnh sửa.
    """
    # Lấy bản nháp có trạng thái DRAFT_STATUS ('Chưa xử lý')
    draft = get_object_or_404(DocumentIncome, pk=pk, status='Chưa xử lý')

    # Cập nhật Status
    # Chuyển sang PENDING_APPROVAL_STATUS ('Đang xử lý')
    draft.status = 'Đang xử lý'
    draft.save()

    # Dùng Leader để xác định người duyệt
    target_profile = draft.Leader
    # LẤY TÊN CHUẨN TỪ USERPROFILE
    leader_name = target_profile.__str__() if target_profile else 'Lãnh đạo'

    messages.success(request, f"Văn bản'{draft.Symbol}' đã được Chuyển cho '{leader_name}' duyệt thành công!")
    return redirect('document_income_list')  # Chuyển hướng về trang danh sách văn bản chính thức


def is_ban_giam_doc(user):
    if not user.is_authenticated:
        return False
    # Ví dụ: Giả sử vai trò Ban Giám đốc có code là 'BGD'
    # Bạn cần đảm bảo user.userprofile tồn tại và có trường 'role'
    try:
        return user.userprofile.role == 'bangiamdoc'
    except AttributeError:
        return False


def is_truong_phong(user):
    if not user.is_authenticated:
        return False
    # Ví dụ: Giả sử vai trò Trưởng phòng có code là 'TP'
    try:
        return user.userprofile.role == 'truongphong'
    except AttributeError:
        return False


@login_required
def document_income_detail_router(request, pk):
    """
    Điều hướng người dùng đến trang chi tiết văn bản đến phù hợp dựa trên vai trò.
    """
    # 1. Ban Giám đốc -> Trang Duyệt
    if is_ban_giam_doc(request.user):
        # 'duyet_van_ban_den_detail' là tên URL cho trang duyệt (duyet_van_ban_den_detail.html)
        return redirect('duyet_van_ban_den_detail', pk=pk)

    # 2. Trưởng phòng -> Trang Chi tiết thường
    elif is_truong_phong(request.user):
        # 'detail_document_income' là tên URL cho trang chi tiết thường (detail_document_income.html)
        return redirect('detail_document_income', pk=pk)

    # 3. Mặc định (Ví dụ: Văn thư) -> Chuyển đến trang chi tiết thường
    return redirect('detail_document_income', pk=pk)

@login_required
def duyet_van_ban_den(request):
    user = request.user

# 1. Lấy UserProfile của người dùng hiện tại
    try:
        # Nếu dùng primary_key=True, tên mặc định là userprofile
        current_profile = user.userprofile
    except AttributeError:
        messages.warning(request, "Tài khoản chưa được gán hồ sơ nhân viên.")
        return render(request, 'duyet_van_ban_den.html', {})

# 2. KIỂM TRA PHÂN QUYỀN TRUY CẬP DỰA TRÊN TRƯỜNG 'role' CỦA UserProfile (SỬA ĐỔI)
    if current_profile.role not in ['bangiamdoc', 'truongphong']:
        messages.error(request, 'Chức năng này chỉ dành cho Ban Giám Đốc và Trưởng Phòng.')
        return redirect('role_redirect')

    # Khởi tạo QuerySet cơ sở
    base_queryset = DocumentIncome.objects.all()

    # Lọc những văn bản được chuyển xử lý TỚI chính họ (Leader=current_profile)
    # và đang ở trạng thái chờ duyệt ('Đang xử lý').
    base_queryset = base_queryset.filter(
        Leader=current_profile,
        status='Đang xử lý'  # Trạng thái chờ Ban Giám Đốc duyệt
    ).order_by('-DocumentIncomeID')

    document_types = DocumentType.objects.all()

    context = {
        'document_types': document_types,
        'urgency_choices': URGENCY_CHOICES,
        'status_choices': STATUS_CHOICES,
        'document_list': base_queryset
    }
    return render(request, 'vanbanden/duyet_van_ban_den.html', context)


@login_required
def duyet_van_ban_den_detail(request, pk):
    document = get_object_or_404(DocumentIncome, pk=pk, status='Đang xử lý')
    user = request.user
    try:
        current_profile = user.userprofile
    except AttributeError:
        messages.warning(request, "Tài khoản chưa được gán hồ sơ nhân viên.")
        return redirect('role_redirect')  # Hoặc một trang lỗi thích hợp

        # Kiểm tra quyền:
    if current_profile.role not in ['bangiamdoc', 'truongphong']:
        messages.error(request, 'Chức năng này chỉ dành cho Ban Giám Đốc và Trưởng Phòng.')
        return redirect('role_redirect')

        # Kiểm tra xem văn bản này có phải là văn bản được gửi cho lãnh đạo này duyệt không
    if document.Leader != current_profile:
        messages.error(request, 'Bạn không có quyền duyệt văn bản này.')
        return redirect('duyet_van_ban_den')  # Quay về danh sách duyệt của mình

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'approve':
            messages.success(request,
                             f'Văn bản "{document.Symbol}" đã được phê duyệt nội bộ. Vui lòng thực hiện phân công xử lý.')

            # Vẫn chuyển hướng đến trang phân công
            return redirect('transfer_document_income', pk=document.pk)

        elif action == 'reject':
            document.status = 'Đã từ chối'
            document.save()
            messages.warning(request, f'Văn bản "{document.Symbol}" đã được trả lại văn thư.')
            return redirect('duyet_van_ban_den')

        elif action == 'back':
            return redirect('duyet_van_ban_den')

        elif action == 'finish':
            if current_profile.role != 'bangiamdoc':
                messages.error(request, 'Chỉ Ban Giám Đốc mới có quyền "Duyệt hoàn thành".')
                return redirect('duyet_van_ban_den_detail', pk=document.pk)
            document.status = 'Đã xử lý'
            document.save()

            # Đồng thời cập nhật lịch sử chuyển giao cũ của Leader thành 'Đã phản hồi'
            current_profile = user.userprofile
            DocumentTransferIncome.objects.filter(
                document=document,
                receiver=current_profile,
                status__in=['Đang xử lý', 'Chưa xử lý']
            ).update(status='Đã phản hồi')

            messages.success(request,
                             f'Văn bản "{document.Symbol}" đã được xử lý hoàn thành và chuyển trả về Văn thư.')
            return redirect('document_income_list')

    context = {
        'document': document,
    }
    return render(request, 'vanbanden/duyet_van_ban_den_detail.html', context)


@login_required
def tra_lai_van_thu(request, pk):
    van_ban = get_object_or_404(DocumentIncome, pk=pk)

    # Lấy profile người dùng
    try:
        current_profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        messages.error(request, "Lỗi hồ sơ người dùng. Vui lòng liên hệ quản trị viên.")
        return redirect('role_redirect')

    # Chỉ BGD mới được trả lại văn thư
    if current_profile.role != 'bangiamdoc':
        messages.error(request, 'Chức năng này chỉ dành cho Ban Giám Đốc.')
        return redirect('role_redirect')

    if request.method == 'POST':
        form = TraLaiVanThuForm(request.POST, request.FILES)

        if form.is_valid():
            ly_do = form.cleaned_data['ly_do_tra_lai']
            file_dinh_kem = form.cleaned_data['file_dinh_kem']
            van_ban.status = 'Đã xử lý'
            van_ban.is_returned = True  # Nên giữ trường này để dễ kiểm tra logic trả lại sau này
            # Lưu lý do trả lại (bạn cần có trường ly_do_tra_lai trong model DocumentIncome)
            van_ban.ly_do_tra_lai = ly_do

            # Lưu file đính kèm (nếu có trường trong model)
            if file_dinh_kem:
                van_ban.file_tra_lai = file_dinh_kem

            van_ban.save()

            messages.success(request, "Đã trả lại văn thư thành công.")
            return redirect('duyet_van_ban_den')

    else:
        form = TraLaiVanThuForm()

    context = {
        'van_ban': van_ban,
        'form': form,
        'current_user_role': current_profile.role,
    }

    return render(request, 'vanbanden/tra_lai_van_thu.html', context)


@login_required
def transfer_document_income(request, pk):
# 1. Lấy văn bản đến
    document = get_object_or_404(DocumentIncome, pk=pk)

# 2. Lấy người dùng hiện tại (là người gửi/người phân công)
    try:
        current_user_profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        # Xử lý trường hợp người dùng chưa có UserProfile
        return redirect('homepage')  # Hoặc trang lỗi phù hợp

# 3. Lấy danh sách nhân viên/người dùng để chuyển giao
    # Loại trừ người gửi hiện tại và những người có role = 'vanthu'
    transferable_users = UserProfile.objects.exclude(user=request.user).exclude(role='vanthu').order_by('department',
                                                                                                        'last_name')

# 4. Lấy lịch sử chuyển giao
    transfers = DocumentTransferIncome.objects.filter(document=document).order_by('-transfer_date')

    if request.method == 'POST':
        # Giả sử DocumentTransferIncomeForm được sử dụng cho cả các trường note và File
        form = DocumentTransferIncomeForm(request.POST, request.FILES)
        if form.is_valid():
            note = form.cleaned_data.get('note')
            file = form.cleaned_data.get('File')

            # Lấy ID của người xử lý chính, người phối hợp, người xem để biết
            main_handler_id = request.POST.get('main_handler')
            co_handlers = request.POST.getlist('co_handler')
            viewers = request.POST.getlist('view_only')

            # Người gửi là UserProfile của người dùng hiện tại
            sender_profile = current_user_profile

            # BỔ SUNG: CẬP NHẬT TRẠNG THÁI CÁC CHUYỂN GIAO CŨ
            # Đánh dấu công việc "Duyệt" (mà Leader là người nhận) là Đã phản hồi
            DocumentTransferIncome.objects.filter(
                document=document,
                receiver=sender_profile,  # Là người vừa thực hiện phân công
                status__in=['Đang xử lý', 'Chưa xử lý']  # Trạng thái công việc cũ
            ).update(status='Đã phản hồi')

            # Hàm trợ giúp để tạo bản ghi chuyển giao
            def create_transfer_income(receiver_profile_id, role_choice):
                try:
                    # Người nhận là UserProfile
                    receiver_profile = UserProfile.objects.get(pk=receiver_profile_id)
                    DocumentTransferIncome.objects.create(
                        document=document,
                        sender=sender_profile,  # Là UserProfile
                        receiver=receiver_profile,  # Là UserProfile
                        role=role_choice,
                        note=note,
                        File=file,
                        status='Đang xử lý'  # Đặt trạng thái mặc định
                    )
                except UserProfile.DoesNotExist:
                    # Bỏ qua nếu không tìm thấy UserProfile
                    print(f"Không tìm thấy UserProfile với ID: {receiver_profile_id}")
                    pass

            # 1. Tạo bản ghi cho người xử lý chính
            if main_handler_id:
                create_transfer_income(main_handler_id, 'Xử lý chính')

            # 2. Tạo bản ghi cho người phối hợp
            for user_id in co_handlers:
                create_transfer_income(user_id, 'Phối hợp')

            # 3. Tạo bản ghi cho người xem để biết
            for user_id in viewers:
                create_transfer_income(user_id, 'Xem để biết')

            # 4. Cập nhật trạng thái văn bản
            document.status = 'Đã duyệt'
            document.save()

            messages.success(request,
                             f'Văn bản "{document.Symbol}" đã được phân công xử lý thành công và chuyển đến người nhận.')

            return redirect('document_income_list')
        else:
            messages.error(request, 'Lỗi khi phân công. Vui lòng kiểm tra lại dữ liệu form.')
            pass

    else:
        form = DocumentTransferIncomeForm()

    return render(request, 'vanbanden/transfer_document_income.html', {
        'document': document,
        'form': form,
        # Truyền danh sách UserProfile để hiển thị trong form chọn người nhận
        'employees': transferable_users,
        'transfers': transfers
    })


@login_required
def detail_document_income(request, pk):
  document = get_object_or_404(DocumentIncome, pk=pk)
  transfers = DocumentTransferIncome.objects.filter(document=document).order_by('-transfer_date')
  return render(request, 'vanbanden/detail_document_income.html', {'document': document, 'transfers': transfers})


@login_required
def reply_document_income(request, pk):
    document = get_object_or_404(DocumentIncome, pk=pk)
    replies = DocumentReplyIncome.objects.filter(document=document).order_by('-reply_date')
    transfers = DocumentTransferIncome.objects.filter(document=document)

    try:
        sender = request.user.userprofile
    except UserProfile.DoesNotExist:
        sender = None

# Nguồn 2: Người đã gửi/nhận chuyển xử lý (Transfers)
    related_transfer_sender_ids = transfers.values_list('sender_id', flat=True)
    related_transfer_receiver_ids = transfers.values_list('receiver_id', flat=True)

    related_userprofile_ids = set(list(related_transfer_sender_ids) + list(related_transfer_receiver_ids))

    if sender:
        related_userprofile_ids.discard(sender.pk)

    employees = UserProfile.objects.filter(pk__in=list(related_userprofile_ids)).order_by('department', 'last_name',
                                                                                          'first_name')

    if not employees.exists() and sender:
        employees = UserProfile.objects.exclude(pk=sender.pk).order_by('department', 'last_name', 'first_name')
    elif not employees.exists():
        employees = UserProfile.objects.all().order_by('department', 'last_name', 'first_name')

    if request.method == 'POST':
        form = DocumentReplyIncomeForm(request.POST, request.FILES)
        receiver_id = request.POST.get('receiver')
        receiver_profile = None

        if not sender:
            form.add_error(None, "Lỗi: Không tìm thấy hồ sơ UserProfile của người gửi.")
            # Dù sao thì form.is_valid() cũng sẽ thất bại nếu sender là None

        # 1. Lấy receiver_profile và kiểm tra tính hợp lệ
        if receiver_id:
            try:
                receiver_profile = UserProfile.objects.get(pk=receiver_id)
            except UserProfile.DoesNotExist:
                form.add_error(None, "Người nhận không hợp lệ.")
                # Nếu người nhận không hợp lệ, thoát và hiển thị lại form
                return render(request, 'reply_document.html',
                              {'document': document, 'form': form, 'replies': replies, 'employees': employees})
        else:
            # Nếu không chọn người nhận
            form.add_error(None, "Vui lòng chọn người nhận phản hồi.")

        # 2. Kiểm tra cuối cùng và tiến hành lưu/cập nhật
        if form.is_valid() and receiver_id and sender and receiver_profile:
            reply = form.save(commit=False)
            reply.document = document
            reply.sender = sender
            reply.receiver = receiver_profile

            # LƯU PHẢN HỒI
            reply.save()

            DocumentTransferIncome.objects.filter(
                document=document,
                receiver=sender,
                status='Đang xử lý'
            ).update(status='Đã phản hồi')

            # --- LOGIC CẬP NHẬT TRẠNG THÁI VĂN BẢN GỐC (ĐÃ TINH CHỈNH) ---
            document.Leader = receiver_profile  # Gán Trưởng phòng/người duyệt mới
            document.status = 'Đang xử lý'  # Đặt lại trạng thái chờ duyệt
            document.save()  # LƯU thay đổi vào DB

            # 3. Tạo DocumentTransferIncome mới (Lịch sử chuyển giao)
            DocumentTransferIncome.objects.create(
                document=document,
                sender=sender,
                receiver=receiver_profile,
                role='Duyệt',  # Thay vì 'nhanvien'
                note=f"{reply.content[:100]}...",
                status='Đang xử lý'
            )
            messages.success(request,
                             f'Phản hồi đã được gửi thành công đến {receiver_profile.last_name} {receiver_profile.first_name}. Công việc đã được chuyển giao.')

            return redirect('document_income_list')

        # Trường hợp form không hợp lệ hoặc thiếu receiver_id (đã add_error ở trên)
        # Chỉ cần render lại form với các lỗi đã được thêm

    else:
        form = DocumentReplyIncomeForm()

    return render(request, 'vanbanden/reply_document.html', {
        'document': document,
        'form': form,
        'transfers': transfers,
        'replies': replies,
        'employees': employees,
    })



# Văn bản đi
# 1. VB đã lưu
def saved_outgoing(request):
    is_bangiamdoc = False
    if request.user.is_authenticated:
        try:
            # Giả định role được lưu trong trường 'role' của UserProfile
            current_profile = request.user.userprofile
            if current_profile.role == 'bangiamdoc':
                is_bangiamdoc = True
        except AttributeError:
            # Xử lý nếu user không có profile
            pass
    # Lấy TẤT CẢ tham số từ URL (Query Parameters)
    search_params = request.GET

    # 1. Khởi tạo truy vấn cơ sở
    documents = DocumentOut.objects.all()  # Giả sử 'Tất cả' hiển thị tất cả VB đi

    # Khởi tạo Q-object cho các điều kiện lọc
    filters = Q()

    # --- 2. Xây dựng tất cả các điều kiện lọc vào đối tượng filters ---

    # Lọc Trích yếu
    trich_yeu = search_params.get('trichYeu')
    if trich_yeu:
        filters &= Q(Abstract__icontains=trich_yeu)

    # Lọc Số ký hiệu
    so_ky_hieu = search_params.get('soKyHieu')
    if so_ky_hieu:
        filters &= Q(DocumentNumber__icontains=so_ky_hieu)

    # Lọc Cơ quan ban hành
    co_quan_ban_hanh = search_params.get('coQuanBanHanh')
    if co_quan_ban_hanh:
        filters &= Q(Agency__icontains=co_quan_ban_hanh)

    # Lọc Năm
    nam = search_params.get('nam')
    if nam and nam.isdigit():
        filters &= Q(IssuedDate__year=int(nam))

    # Lọc Loại văn bản (loại bỏ việc áp dụng filters sớm)
    loai_van_ban_id = search_params.get('loaiVanBan')
    if loai_van_ban_id:
        filters &= Q(DocumentType_id=loai_van_ban_id)

    # Lọc theo Ngày (IssuedDate) (Đoạn này đã được tối ưu hóa)
    tu_ngay_str = search_params.get('tuNgay')
    den_ngay_str = search_params.get('denNgay')

    try:
        if tu_ngay_str:
            tu_ngay_date = datetime.strptime(tu_ngay_str, '%Y-%m-%d').date()
            filters &= Q(IssuedDate__gte=tu_ngay_date)

        if den_ngay_str:
            den_ngay_date = datetime.strptime(den_ngay_str, '%Y-%m-%d').date()
            filters &= Q(IssuedDate__lte=den_ngay_date)

    except ValueError:
        pass  # Bỏ qua nếu định dạng ngày không hợp lệ

    # --- 3. Áp dụng TẤT CẢ bộ lọc VÀ truy vấn loại văn bản ---
    # CHỈ GỌI FILTER MỘT LẦN!
    documents = documents.filter(filters).order_by('-IssuedDate')

    # BƯỚC QUAN TRỌNG: Truy vấn TẤT CẢ các loại văn bản từ Database
    document_types = DocumentType.objects.all()

    context = {
        'documents': documents,
        'request': request,
        'active_tab': 'saved',
        'document_types': document_types,  # Dữ liệu này sẽ làm Select Box hoạt động
        'is_bangiamdoc': is_bangiamdoc,
    }

    return render(request, 'vanbandi/saved_outgoing.html', context)

# 2. VB chờ xử lý (Trang mặc định)
# 2. VB chờ xử lý (Trang mặc định)
# C:\Users\Admin\PycharmProjects\LTW\cuoiky\vbdieuhanh\views.py

# 2. VB chờ xử lý (Trang mặc định)
@login_required
def pending_outgoing(request):
    user = request.user
    sender_profile = getattr(request.user, 'userprofile', None)

    if not sender_profile:
        # Nếu không tìm thấy profile, trả về QuerySet rỗng
        documents = DocumentOut.objects.none()
        document_types = DocumentType.objects.all()

        context = {
            'documents': documents,
            'active_tab': 'pending',
            'document_types': document_types
        }
        return render(request, 'vanbandi/pending_outgoing.html', context)

    # 1. Xác định Trạng thái chuyển giao cần lọc (trên DocumentTransferOut.status)
    if sender_profile.role == 'bangiamdoc':
        # Nếu là BGD, ta lọc theo trạng thái chuyển tiếp 'Chờ BGD duyệt'
        required_transfer_status = 'Chờ BGD duyệt'
    else:
        # Với các vai trò khác, ta lọc theo trạng thái chuyển tiếp 'Chờ xử lý'
        required_transfer_status = 'Chờ xử lý'

        # 2. ✅ FIX: Sửa lỗi FieldError bằng cách dùng mối quan hệ ngược
    # Trường receiver trên DocumentTransferOut là UserProfile (sender_profile)
    base_documents = DocumentOut.objects.filter(
        # Lọc DocumentOut mà DocumentTransferOut có receiver là UserProfile hiện tại
        transfers_out__receiver=sender_profile,
        # VÀ DocumentTransferOut có status là required_transfer_status
        transfers_out__status=required_transfer_status
    ).distinct()  # Dùng distinct() để tránh trùng lặp

    # Khởi tạo Q-object cho các điều kiện lọc bổ sung từ form
    search_params = request.GET
    filters = Q()

    # --- 3. Logic Lọc theo Form Tìm Kiếm (Giữ nguyên và sửa tên trường đã biết) ---

    # Lọc Trích yếu (Abstract)
    trich_yeu = search_params.get('trichYeu')
    if trich_yeu:
        filters &= Q(Abstract__icontains=trich_yeu)

    # Lọc Số ký hiệu (Symbol)
    so_ky_hieu = search_params.get('soKyHieu')
    if so_ky_hieu:
        filters &= Q(Symbol__icontains=so_ky_hieu)

        # Lọc Cơ quan ban hành (IssuePlace)
    co_quan_ban_hanh = search_params.get('coQuanBanHanh')
    if co_quan_ban_hanh:
        filters &= Q(IssuePlace__icontains=co_quan_ban_hanh)

        # Lọc Năm
    nam = search_params.get('nam')
    if nam and nam.isdigit():
        filters &= Q(IssuedDate__year=int(nam))

    # Lọc Loại văn bản
    loai_van_ban_id = search_params.get('loaiVanBan')
    if loai_van_ban_id:
        filters &= Q(DocumentType_id=loai_van_ban_id)

    # Lọc theo Ngày (IssuedDate)
    tu_ngay_str = search_params.get('tuNgay')
    den_ngay_str = search_params.get('denNgay')

    try:
        # Đảm bảo bạn đã import datetime từ .models hoặc từ datetime
        if tu_ngay_str:
            tu_ngay_date = datetime.strptime(tu_ngay_str, '%Y-%m-%d').date()
            filters &= Q(IssuedDate__gte=tu_ngay_date)

        if den_ngay_str:
            den_ngay_date = datetime.strptime(den_ngay_str, '%Y-%m-%d').date()
            filters &= Q(IssuedDate__lte=den_ngay_date)

    except ValueError:
        pass

    # 4. Áp dụng các bộ lọc form vào truy vấn cơ sở
    documents = base_documents.filter(filters).order_by('-DocumentOutID')

    # 5. Chuẩn bị Context
    document_types = DocumentType.objects.all()

    context = {
        'documents': documents,
        'request': request,
        'active_tab': 'pending',
        'document_types': document_types,
        # Thêm biến trạng thái để template có thể giữ lại trạng thái tab
        'required_status': required_transfer_status
    }

    return render(request, 'vanbandi/pending_outgoing.html', context)

# 3. VB đã duyệt
@login_required
def process_out_approved(request):
    # 1. Lọc cơ sở: Chỉ lấy văn bản có trạng thái 'Đã duyệt'
    base_documents = DocumentOut.objects.filter(Status3='Đã duyệt')

    # Khởi tạo Q-object và lấy tham số tìm kiếm
    search_params = request.GET
    filters = Q()

    # --- 2. Thêm Logic Lọc theo Form Tìm Kiếm ---

    # Lọc Trích yếu
    trich_yeu = search_params.get('trichYeu')
    if trich_yeu:
        filters &= Q(Abstract__icontains=trich_yeu)

    # Lọc Số ký hiệu
    so_ky_hieu = search_params.get('soKyHieu')
    if so_ky_hieu:
        filters &= Q(DocumentNumber__icontains=so_ky_hieu)

        # Lọc Cơ quan ban hành
    co_quan_ban_hanh = search_params.get('coQuanBanHanh')
    if co_quan_ban_hanh:
        filters &= Q(Agency__icontains=co_quan_ban_hanh)

        # Lọc Năm
    nam = search_params.get('nam')
    if nam and nam.isdigit():
        filters &= Q(IssuedDate__year=int(nam))

    # Lọc Loại văn bản
    loai_van_ban_id = search_params.get('loaiVanBan')
    if loai_van_ban_id:
        filters &= Q(DocumentType_id=loai_van_ban_id)

        # Lọc theo Ngày (IssuedDate)
    tu_ngay_str = search_params.get('tuNgay')
    den_ngay_str = search_params.get('denNgay')

    try:
        if tu_ngay_str:
            tu_ngay_date = datetime.strptime(tu_ngay_str, '%Y-%m-%d').date()
            filters &= Q(IssuedDate__gte=tu_ngay_date)

        if den_ngay_str:
            den_ngay_date = datetime.strptime(den_ngay_str, '%Y-%m-%d').date()
            filters &= Q(IssuedDate__lte=den_ngay_date)

    except ValueError:
        pass

        # 3. Áp dụng các bộ lọc form vào truy vấn cơ sở
    documents = base_documents.filter(filters).order_by('-IssuedDate')

    # 4. Chuẩn bị Context
    document_types = DocumentType.objects.all()  # Lấy danh sách loại văn bản cho select box

    context = {
        'documents': documents,
        'request': request,  # Cần thiết để HTML giữ lại giá trị tìm kiếm
        'active_tab': 'approved',
        'document_types': document_types,
    }

    return render(request, 'vanbandi/process_out_approved.html', context)

# 4. VB đã phát hành
@login_required
def released_outgoing(request):  # VB đã phát hành
    # 1. Lọc cơ sở: Chỉ lấy văn bản có trạng thái 'Đã phát hành'
    base_documents = DocumentOut.objects.filter(Status3='Đã phát hành')

    # Khởi tạo Q-object và lấy tham số tìm kiếm
    search_params = request.GET
    filters = Q()

    # --- 2. Thêm Logic Lọc theo Form Tìm Kiếm ---

    # Lọc Trích yếu
    trich_yeu = search_params.get('trichYeu')
    if trich_yeu:
        filters &= Q(Abstract__icontains=trich_yeu)

    # Lọc Số ký hiệu
    so_ky_hieu = search_params.get('soKyHieu')
    if so_ky_hieu:
        filters &= Q(DocumentNumber__icontains=so_ky_hieu)

        # Lọc Cơ quan ban hành
    co_quan_ban_hanh = search_params.get('coQuanBanHanh')
    if co_quan_ban_hanh:
        filters &= Q(Agency__icontains=co_quan_ban_hanh)

        # Lọc Năm
    nam = search_params.get('nam')
    if nam and nam.isdigit():
        filters &= Q(IssuedDate__year=int(nam))

    # Lọc Loại văn bản
    loai_van_ban_id = search_params.get('loaiVanBan')
    if loai_van_ban_id:
        filters &= Q(DocumentType_id=loai_van_ban_id)

        # Lọc theo Ngày (IssuedDate)
    tu_ngay_str = search_params.get('tuNgay')
    den_ngay_str = search_params.get('denNgay')

    try:
        if tu_ngay_str:
            tu_ngay_date = datetime.strptime(tu_ngay_str, '%Y-%m-%d').date()
            filters &= Q(IssuedDate__gte=tu_ngay_date)

        if den_ngay_str:
            den_ngay_date = datetime.strptime(den_ngay_str, '%Y-%m-%d').date()
            filters &= Q(IssuedDate__lte=den_ngay_date)

    except ValueError:
        pass

        # 3. Áp dụng các bộ lọc form vào truy vấn cơ sở
    documents = base_documents.filter(filters).order_by('-IssuedDate')

    # 4. Chuẩn bị Context
    document_types = DocumentType.objects.all()  # Lấy danh sách loại văn bản cho select box

    context = {
        'documents': documents,
        'request': request,  # Cần thiết để HTML giữ lại giá trị tìm kiếm
        'active_tab': 'released',
        'document_types': document_types,
    }

    return render(request, 'vanbandi/released_outgoing.html', context)

@login_required
def update_document_out(request, pk):
    # Lấy văn bản cần cập nhật, nếu không tìm thấy thì báo lỗi 404
    document = get_object_or_404(DocumentOut, pk=pk)

    # Đảm bảo chỉ những người có quyền (ví dụ: người tạo, văn thư) mới được chỉnh sửa
    # Ví dụ: if document.creator != request.user.employee and not request.user.is_superuser:
    #     return redirect('access_denied')

    if request.method == 'POST':
        # Gán dữ liệu POST và instance (đối tượng) hiện tại vào Form
        form = DocumentOutUpdateForm(request.POST, instance=document)
        if form.is_valid():
            form.save()
            # Chuyển hướng về trang chi tiết sau khi cập nhật thành công
            # (Giả định URL chi tiết của bạn là 'detail_document_out')
            return redirect('detail_document_out', pk=document.pk)
    else:
        # Nếu là GET request, tạo form với dữ liệu hiện tại
        form = DocumentOutUpdateForm(instance=document)

    context = {
        'form': form,
        'document': document,
        'active_tab': 'saved', # Đặt tab phù hợp
    }
    return render(request, 'vanbandi/update_document_out.html', context)

def find_head_of_management():
    """Tìm UserProfile của Ban Giám đốc (Giả định role là 'bangiamdoc')."""
    try:
        # Giả sử BGD có role='bangiamdoc'. Lấy người đầu tiên nếu có nhiều.
        return UserProfile.objects.filter(role='bangiamdoc').first()
    except Exception:
        return None
def find_head_of_department(department_name):
    """Tìm Trưởng phòng (UserProfile) dựa trên tên phòng ban."""
    try:
        truong_phong = UserProfile.objects.get(
            role='truongphong',
            department=department_name
        )
        return truong_phong
    except UserProfile.DoesNotExist:
        return None
    except UserProfile.MultipleObjectsReturned:
        return UserProfile.objects.filter(role='truongphong', department=department_name).first()


@login_required
def create_document_out(request):
    # Luôn lấy danh sách văn bản đi để hiển thị dưới form
    documents = DocumentOut.objects.all().order_by('-DocumentOutID')

    # Khởi tạo form
    form = DocumentOutForm(request.POST or None, request.FILES or None)

    if request.method == "POST":
        action = request.POST.get('action')

        if form.is_valid():
            document = form.save(commit=False)
            sender_profile = getattr(request.user, 'userprofile', None)

            if not sender_profile:
                messages.error(request, "Lỗi: Không tìm thấy hồ sơ người dùng.")
                # Sử dụng render() để không chuyển hướng và hiển thị lỗi
                context = {'form': form, 'documents': documents}
                return render(request, 'create_document_out.html', context)

            document.creator = sender_profile
            processor = None
            initial_status = 'Nháp'

            if action == 'publish':

                # --- LOGIC XÁC ĐỊNH NGƯỜI XỬ LÝ (GIỮ NGUYÊN) ---
                head_of_sender_dept = find_head_of_department(sender_profile.department)
                is_sender_head = (
                        head_of_sender_dept is not None and
                        head_of_sender_dept.pk == sender_profile.pk
                )

                if is_sender_head:
                    # TRƯỜNG HỢP 1: TRƯỞNG PHÒNG TẠO -> CHUYỂN BAN GIÁM ĐỐC
                    bangiamdoc = find_head_of_management()
                    if bangiamdoc:
                        processor = bangiamdoc
                        initial_status = 'Chờ BGD duyệt'
                else:
                    # TRƯỜNG HỢP 2: NHÂN VIÊN TẠO -> CHUYỂN TRƯỞNG PHÒNG DUYỆT
                    truong_phong = head_of_sender_dept
                    if truong_phong:
                        processor = truong_phong
                        initial_status = 'Chờ xử lý'

                document.current_processor = processor
                document.Status3 = initial_status

                if processor:
                    messages.success(request, "Thêm văn bản đi thành công.")
                else:
                    messages.warning(request, "Thêm văn bản đi thành công, nhưng không tìm thấy người xử lý cấp trên.")

            elif action == 'draft':
                # --- XỬ LÝ LƯU BẢN NHÁP ---
                document.Status3 = 'Nháp'
                document.current_processor = None
                messages.info(request, "VB đã được lưu lại dưới dạng Nháp.")

            document.save()

            # Khởi tạo lại form trống sau khi save thành công
            form = DocumentOutForm()
            # Cập nhật lại danh sách documents để hiển thị ngay VB vừa thêm
            documents = DocumentOut.objects.all().order_by('-DocumentOutID')

            # --- KHÔNG DÙNG redirect, CHỈ DÙNG render() LẠI TRANG HIỆN TẠI ---
            context = {'form': form, 'documents': documents}
            return render(request, 'vanbandi/create_document_out.html', context)

        # Xử lý Form Invalid
        messages.error(request, "Vui lòng nhập nội dung xử lý hợp lệ.")
        # Sử dụng render() để giữ dữ liệu form và hiển thị lỗi
        context = {'form': form, 'documents': documents}
        return render(request, 'vanbandi/create_document_out.html', context)

    # GET Request
    context = {
        'form': form,
        'documents': documents,  # Truyền danh sách VB để hiển thị khi load trang
    }
    return render(request, 'vanbandi/create_document_out.html', context)

def transfer_document_out(request, pk):
    document = get_object_or_404(DocumentOut, pk=pk)

    # ✅ THAY THẾ: Lấy danh sách từ UserProfile
    userprofiles = UserProfile.objects.all().order_by('department', 'last_name')

    # Lấy lịch sử chuyển xử lý
    transfers = DocumentTransferOut.objects.filter(document=document).order_by('-transfer_date')

    # ✅ THAY THẾ: Lấy sender là UserProfile
    sender_profile = getattr(request.user, 'userprofile', None)
    # Nếu sender_profile không tồn tại, bạn cần xử lý lỗi hoặc gán một giá trị mặc định.
    if not sender_profile:
        messages.error(request, "Tài khoản người gửi chưa có hồ sơ người dùng.")
        return redirect('some_error_page')  # Redirect đến trang lỗi

    if request.method == 'POST':
        form = DocumentTransferOutForm(request.POST, request.FILES)
        if form.is_valid():
            note = form.cleaned_data.get('note')
            file = form.cleaned_data.get('File')

            main_handler_id = request.POST.get('main_handler')
            co_handlers = request.POST.getlist('co_handler')
            viewers = request.POST.getlist('view_only')

            # ✅ SỬA LOGIC: Lấy receiver là UserProfile

            def create_transfer(receiver_id, role, note, file, sender):
                try:
                    receiver = UserProfile.objects.get(pk=receiver_id)
                    DocumentTransferOut.objects.create(
                        document=document,
                        sender=sender,  # Sender là UserProfile
                        receiver=receiver,  # Receiver là UserProfile
                        role=role,
                        note=note,
                        File=file,
                        status='Chờ xử lý'
                    )
                except UserProfile.DoesNotExist:
                    # Xử lý trường hợp không tìm thấy profile
                    messages.warning(request, f"Không tìm thấy hồ sơ người dùng với ID: {receiver_id}")
                    pass

            # Xử lý Xử lý chính (main_handler)
            if main_handler_id:
                # 1. Gán current_processor cho DocumentOut
                try:
                    main_handler_profile = UserProfile.objects.get(pk=main_handler_id)
                    document.current_processor = main_handler_profile
                except UserProfile.DoesNotExist:
                    messages.warning(request, "Không tìm thấy hồ sơ của người xử lý chính.")
                    pass

                # 2. Tạo bản ghi chuyển xử lý cho Xử lý Chính
                create_transfer(main_handler_id, 'Xử lý chính', note, file, sender_profile)

            # Xử lý Phối hợp (co_handlers) - BẢO ĐẢM KHÔNG BỊ THỤT LỀ SÂU
            for profile_id in co_handlers:
                create_transfer(profile_id, 'Phối hợp', note, file, sender_profile)

            # Xử lý Xem để biết (viewers) - BẢO ĐẢM KHÔNG BỊ THỤT LỀ SÂU
            for profile_id in viewers:
                create_transfer(profile_id, 'Xem để biết', note, file, sender_profile)

            # Cập nhật trạng thái và lưu lại DocumentOut
            document.Status3 = 'Chờ xử lý'
            document.save()

            messages.success(request, f"Đã phân công xử lý văn bản '{document.Symbol}'.")
            return redirect('detail_document_out_approved', pk=document.pk)
        else:
            messages.error(request, "Vui lòng nhập nội dung xử lý hợp lệ.")

    else:
        form = DocumentTransferOutForm()

    return render(request, 'vanbandi/transfer_document_out.html', {
        'document': document,
        'form': form,
        'userprofiles': userprofiles,  # ✅ Đổi tên context từ 'employees' thành 'userprofiles'
        'transfers': transfers
    })

def document_out_published_list_view(request):
    """
    Hiển thị danh sách Văn bản Đi đã được cấp số ('Published') và xử lý bộ lọc.
    """
    STATUS_PUBLISHED = 'Published'

    # SỬ DỤNG ORM THỰC TẾ
    documents_query = DocumentOut.objects.filter(Status3=STATUS_PUBLISHED).order_by('-IssuedDate')

    # 1. Xử lý logic lọc từ form tìm kiếm (GET request)
    symbol_filter = request.GET.get('Symbol')
    urgency_filter = request.GET.get('Urgency')
    start_date_str = request.GET.get('start_date')
    end_date_str = request.GET.get('end_date')

    # KÍCH HOẠT LỌC VỚI ORM THỰC TẾ:
    if symbol_filter: documents_query = documents_query.filter(Symbol__icontains=symbol_filter)
    if urgency_filter and urgency_filter != 'all': documents_query = documents_query.filter(Urgency=urgency_filter)

    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            documents_query = documents_query.filter(IssuedDate__gte=start_date)
        except ValueError:
            messages.error(request, "Định dạng ngày bắt đầu không hợp lệ.")

    if end_date_str:
        try:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            documents_query = documents_query.filter(IssuedDate__lte=end_date)
        except ValueError:
            messages.error(request, "Định dạng ngày kết thúc không hợp lệ.")

    documents_published = documents_query  # Lấy kết quả cuối cùng

    context = {
        'documents_published': documents_published,
    }

    return render(request, 'vanbandi/document_out_published_list.html', context)

def detail_assign_symbol(request, doc_id):
    """
    Hàm view để lấy chi tiết văn bản đi (DocumentOut) dựa trên ID và
    render trang cấp số/ký hiệu (detail_assign_symbol.html).
    """
    try:
        # SỬ DỤNG ORM THỰC TẾ
        # Ghi chú: Django tự động ánh xạ pk=doc_id tới trường khóa chính (ví dụ: DocumentOutID)
        document = get_object_or_404(DocumentOut, pk=doc_id)
    except Exception as e:
        messages.error(request, f"Lỗi truy vấn dữ liệu: {e}")
        return redirect("document_out_list")

    context = {
        'document': document,  # Đối tượng văn bản đã được lấy từ DB
    }

    # Render template chi tiết cấp số (Bạn cần tạo tệp detail_assign_symbol.html)
    return render(request, 'vanbandi/detail_assign_symbol.html', context)


# Trong views.py
# === HÀM HIỂN THỊ FORM CẤP SỐ & XỬ LÝ POST CẤP SỐ (document_out_assign_symbol) ===
@login_required
def document_out_assign_symbol(request, doc_id):
    """
    Xử lý hiển thị form cấp số (GET) và cấp số chính thức (POST).
    """

    # 1. Truy vấn văn bản
    document = get_object_or_404(DocumentOut, pk=doc_id)

    # 2. KIỂM TRA TRẠNG THÁI: Chỉ cho phép cấp số nếu đang chờ
    if document.Status3 != 'PendingNum':
        messages.warning(request, "Văn bản đã được cấp số hoặc có trạng thái không hợp lệ.")
        return redirect('detail_assign_symbol', doc_id=doc_id)

    # 3. Sử dụng FORM
    try:
        from .forms import DocumentOutAssignSymbolForm  # Sử dụng tên Form chuẩn theo forms.py
        form = DocumentOutAssignSymbolForm(request.POST or None, instance=document)
    except ImportError:
        messages.error(request, "Lỗi: Vui lòng tạo lớp DocumentOutAssignSymbolForm trong forms.py.")
        return redirect('detail_assign_symbol', doc_id=doc_id)

    if request.method == 'POST':
        if form.is_valid():
            # CẤP SỐ THỰC TẾ
            updated_document = form.save(commit=False)

            # ✅ SỬA LỖI TRẠNG THÁI: Dùng Status3
            updated_document.Status3 = 'Published'  # Đặt trạng thái đã xuất bản
            updated_document.save()

            messages.success(request, f"Đã cấp số/ký hiệu thành công cho văn bản: {document.Abstract}!")

            # ✅ SỬA LỖI CHUYỂN HƯỚNG: Dùng tên URL 'document_out_published_list'
            return redirect(reverse('document_out_published_list'))
        else:
            messages.error(request, "Vui lòng kiểm tra lại thông tin cấp số. Có lỗi xảy ra trong form.")

    # else (GET request)
    context = {
        'document': document,
        'form': form,
    }

    return render(request, 'vanbandi/document_out_assign_symbol.html', context)


@login_required
@user_passes_test(lambda u: u.userprofile.role in ['bangiamdoc', 'truongphong', 'vanthu'])
def transfer_to_assign_symbol(request, pk):
    document = get_object_or_404(DocumentOut, pk=pk)

    # 1. KIỂM TRA TRẠNG THÁI
    if document.Status3 != 'Đã duyệt':
        messages.error(request, "Văn bản chưa được duyệt.")
        return redirect('detail_document_out', pk=pk)

    try:
        # 2. TÌM VĂN THƯ CẤP SỐ (Giả sử vai trò là 'vanthu_capso')
        # Bạn cần có Department (Phòng ban) hoặc User (Người dùng) có vai trò này.
        # Ở đây giả sử bạn tạo một DocumentTransferOut mới chuyển cho Văn thư Cấp số

        # BƯỚC ĐỊNH NGHĨA NƠI NHẬN: (Tùy thuộc vào model của bạn)
        # Ví dụ: Tìm một Department có tên 'Văn thư'
        vanthu_department = Department.objects.get(name='Văn thư')

        # 3. THỰC HIỆN CHUYỂN (Tạo DocumentTransferOut mới)
        DocumentTransferOut.objects.create(
            document=document,
            sender=request.user.employee,  # Giả sử User liên kết với Employee
            receiver_department=vanthu_department,
            note=f"Chuyển đến Văn thư cấp số, người gửi: {request.user.get_full_name()}",
            status='Chờ cấp số',  # Trạng thái mới
            role='Văn thư'  # Vai trò người nhận
        )

        # 4. CẬP NHẬT TRẠNG THÁI VĂN BẢN (Optional: Tùy theo workflow của bạn)
        document.Status3 = 'Chờ cấp số'
        document.save()

        messages.success(request, f"Văn bản '{document.Abstract}' đã được chuyển thành công cho Văn thư Cấp số.")

    except Department.DoesNotExist:
        messages.error(request, "Không tìm thấy Phòng ban Văn thư để chuyển.")
    except Exception as e:
        messages.error(request, f"Lỗi trong quá trình chuyển: {e}")

    # Chuyển về trang chi tiết
    return redirect('detail_document_out', pk=pk)

def assign_symbol_out(request):
    """
    Hiển thị danh sách Văn bản Đi chờ cấp số và xử lý bộ lọc.
    Sử dụng trạng thái 'PendingNum' để lọc.
    """
    STATUS_CHO_CAP_SO = 'PendingNum'

    # SỬ DỤNG ORM THỰC TẾ: LẤY TẤT CẢ VB CÓ TRẠNG THÁI 'PendingNum'
    documents_query = DocumentOut.objects.filter(Status3=STATUS_CHO_CAP_SO).order_by('-DocumentOutID')

    # 1. Xử lý logic lọc
    symbol_filter = request.GET.get('Symbol') or request.GET.get('so_ky_hieu')
    urgency_filter = request.GET.get('Urgency') or request.GET.get('cap_do')
    start_date_str = request.GET.get('start_date')
    end_date_str = request.GET.get('end_date')

    # KÍCH HOẠT LỌC VỚI ORM THỰC TẾ:
    if symbol_filter:
        documents_query = documents_query.filter(Symbol__icontains=symbol_filter)

    if urgency_filter and urgency_filter != 'all':
        documents_query = documents_query.filter(Urgency=urgency_filter)

    if start_date_str:
        try:
            filter_start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            # Giả định trường ngày của bạn là IssuedDate hoặc DateSent
            documents_query = documents_query.filter(IssuedDate__gte=filter_start_date)
        except ValueError:
            # Bạn có thể dùng messages.error ở đây
            pass

    if end_date_str:
        try:
            filter_end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            # Giả định trường ngày của bạn là IssuedDate hoặc DateSent
            documents_query = documents_query.filter(IssuedDate__lte=filter_end_date)
        except ValueError:
            # Bạn có thể dùng messages.error ở đây
            pass

    # Lấy kết quả cuối cùng (sau khi lọc)
    documents_to_assign = documents_query

    # 2. Chuẩn bị context
    context = {
        'documents_to_assign': documents_to_assign,
        # Giữ lại giá trị lọc để hiển thị lại trên form
        'symbol_filter': symbol_filter,
        'urgency_filter': urgency_filter,
        'start_date_str': start_date_str,
        'end_date_str': end_date_str,
    }

    return render(request, 'vanbandi/assign_symbol_out.html', context)

def draft_out_detail(request, pk):
    """
    Hiển thị và xử lý chỉnh sửa một bản nháp cụ thể (dựa trên primary key - pk).
    """
    # ✅ Đã dùng Status3: Lấy bản nháp NGAY LẬP TỨC
    draft = get_object_or_404(DocumentOut, pk=pk, Status3='Draft')

    form = None

    # ------------------ Xử lý POST (Khi người dùng bấm Lưu hoặc Phát hành) ------------------
    if request.method == 'POST':
        # Dùng instance=draft để Form biết rằng nó đang CẬP NHẬT bản ghi này
        form = DocumentOutForm(request.POST, request.FILES, instance=draft)

        if form.is_valid():
            action_type = request.POST.get('action')  # Lấy giá trị nút bấm (publish/none)
            document = form.save(commit=False)

            if action_type == 'publish':
                # Nếu bấm nút Phát hành
                # ✅ Sửa lỗi: Cập nhật Status3 thành 'Published'
                document.Status3 = 'Published'
                document.save()
                messages.success(request, f"Văn bản {document.Symbol} đã được Phát hành chính thức!")
                return redirect('document_out_list')  # Quay về trang danh sách chính
            else:
                # Nếu chỉ bấm nút Lưu Thay Đổi
                document.save()
                messages.success(request, "Bản nháp đã được cập nhật thành công!")
                return redirect('saved_outgoing')  # Quay về trang danh sách bản nháp
        else:
            # Khối xử lý khi form KHÔNG HỢP LỆ
            print("\n====================================")
            print("LỖI FORM CHI TIẾT KHI CỐ GẮNG PHÁT HÀNH:")
            print(form.errors)
            print("====================================\n")

            # Thông báo lỗi hiển thị trên giao diện
            messages.error(request, "Vui lòng kiểm tra lại thông tin. Có lỗi xảy ra!")

    # ------------------ Xử lý GET (Lần đầu truy cập) ------------------
    else:
        # Load form với dữ liệu của bản nháp hiện tại
        form = DocumentOutForm(instance=draft)

    # ------------------ Context ------------------
    context = {
        'draft': draft,
        'form': form,  # Bây giờ 'form' và 'draft' luôn có giá trị
        'document_types': DocumentType.objects.all(),
        'urgency_choices': URGENCY_CHOICES,
    }
    return render(request, 'vanbandi/draft_out_detail.html', context)

def process_document_out(request, document_id):
    # 1. Kiểm tra trường hợp truy cập danh sách chung (khi ID là 0)
    if document_id == 0:
        # Đây là trang danh sách/tra cứu chung (như Hình 3 bạn muốn)

        # Bạn có thể thêm logic lấy danh sách văn bản chờ xử lý tại đây
        # documents_to_process = DocumentOut.objects.filter(status='choxuly')

        context = {
            'is_list_view': True,
            # 'documents': documents_to_process
        }

    # 2. Trường hợp xử lý văn bản cụ thể (khi ID > 0)
    else:
        # Nếu document_id > 0, chúng ta tìm kiếm văn bản chi tiết
        try:
            document = get_object_or_404(DocumentOut, pk=document_id)
            context = {
                'is_list_view': False,
                'document': document
            }
        except Exception:
            # Nếu ID không tồn tại, Django tự động báo 404 từ get_object_or_404
            raise

    # Render template (sử dụng template mà bạn muốn có giao diện chi tiết)
    return render(request, 'vanbandi/process_document_out.html', context)

def document_out_list(request):
  query = Q()
  nd = request.GET.get('nd', '').strip()
  loaivanban = request.GET.get('loaivanban', '').strip()
  sokyhieu = request.GET.get('sokyhieu', '').strip()
  noibanhanh = request.GET.get('noibanhanh', '').strip()
  nguoikyduyet = request.GET.get('nguoikyduyet', '').strip()
  ngaybanhanh = request.GET.get('ngaybanhanh', '').strip()
  ngayhethieuluc = request.GET.get('ngayhethieuluc','').strip()
  trangthai = request.GET.get('status', '').strip()
  dokhan = request.GET.get('dokhan', '').strip()


  if loaivanban:
      query &= Q(DocumentType__DocumentTypeName__icontains=loaivanban)
  if dokhan:
      query &= Q(Urgency__icontains=dokhan)
  if nd:
      query &= Q(Summary__icontains=nd)
  if sokyhieu:
      query &= Q(Symbol__icontains=sokyhieu)
  if noibanhanh:
      query &= Q(IssuePlace__icontains=noibanhanh)
  if nguoikyduyet:
      query &= Q(Signer__icontains=nguoikyduyet)
  if ngaybanhanh:
      query &= Q(IssuedDate__gte=ngaybanhanh)
  if ngayhethieuluc:
      query &= Q(ExpiredDate__gte=ngayhethieuluc)
  if trangthai:
      query &= Q(status__icontains=trangthai)


  documents = (DocumentOut.objects.filter(query).order_by('-IssuedDate'))


  document_types = DocumentType.objects.all()


  context = {
      'documents': documents,
      'filters': {
          'loaivanban': request.GET.get('loaivanban', '').strip(),
          'nd': nd,
          'sokyhieu': sokyhieu,
          'noibanhanh': noibanhanh,
          'nguoikyduyet': nguoikyduyet,
          'ngaybanhanh': ngaybanhanh,
          'ngayhethieuluc': ngayhethieuluc,
          'status': trangthai,
          'dokhan': request.GET.get('dokhan', '').strip(),
      },
      'count': documents.count(),
      'document_types': document_types,
      'urgency_choices': URGENCY_CHOICES,
      'status_choices': STATUS_CHOICES,
  }
  return render(request, 'document_out_list.html', context)

def publish_draft_out(request, pk):
  """
  Phát hành nhanh một bản nháp mà không cần qua trang chỉnh sửa.
  """
  # Lấy bản nháp, nếu không tìm thấy hoặc Status không phải Draft thì báo lỗi 404
  draft = get_object_or_404(DocumentOut, pk=pk, Status='Draft')


  # Cập nhật Status
  draft.Status3 = 'Published'
  draft.save()
  messages.success(request, f"Văn bản {draft.Symbol} đã được Phát hành thành công!")
  return redirect(reverse('document_out_published_list_view'))# Chuyển hướng về trang danh sách văn bản chính thức

def process_document_detail(request, pk):
    # Lấy văn bản dựa trên Primary Key (pk)
    document = get_object_or_404(DocumentOut, pk=pk)

    context = {
        'document': document,
        # Giữ active_tab là 'saved' để làm sáng đúng tab
        'active_tab': 'saved',
        # Thêm các logic khác liên quan đến quy trình xử lý tại đây
    }

    # Render template mới
    return render(request, 'vanbandi/process_document_detail.html', context)

def transfer_secretary(request, pk):
    document = get_object_or_404(DocumentOut, pk=pk)
    approver_list = Employee.objects.filter(Position='Văn thư').order_by('EmployeeName')

    if request.method == 'POST':
        approver_pk = request.POST.get('approver_pk')

        if approver_pk:
            approver_employee = get_object_or_404(Employee, pk=approver_pk)

            # CẬP NHẬT GÁN: document.status và document.current_processor
            document.status = 'Chờ Văn Thư'  # KHỚP VỚI LỌC
            document.current_processor = approver_employee  # KHỚP VỚI LỌC
            document.save()

        # Chuyển hướng về trang chờ xử lý (Không dùng pk)
        return redirect('process_out_pending')

    context = {
        'document': document,
        'approver_list': approver_list,
    }
    return render(request, 'vanbandi/transfer_secretary.html', context)


# ===================================================================
# C. HÀM CHUYỂN TRƯỞNG PHÒNG (transfer_collaborators) - ĐÃ THÊM LOGIC GÁN
# ===================================================================
def transfer_collaborators(request, pk):
    document = get_object_or_404(DocumentOut, pk=pk)

    # Lấy danh sách Trưởng phòng/người phối hợp
    collaborators_list = Employee.objects.filter(Position='Trưởng phòng').order_by('EmployeeName')

    if request.method == 'POST':
        # Giả định ID của cán bộ xử lý chính được gửi lên bằng trường 'collaborator_pk'
        collaborator_pk = request.POST.get('collaborator_pk')

        if collaborator_pk:
            # 1. Lấy đối tượng Trưởng phòng được chọn
            collaborator_employee = get_object_or_404(Employee, pk=collaborator_pk)

            # 2. CẬP NHẬT GÁN: document.status và document.current_processor
            document.status = 'Chờ Trưởng Phòng'  # KHỚP VỚI LỌC
            document.current_processor = collaborator_employee  # KHỚP VỚI LỌC
            document.save()

        # Chuyển hướng về trang chờ xử lý (Không dùng pk)
        return redirect('process_out_pending')

    context = {
        'document': document,
        'collaborators_list': collaborators_list,  # Truyền danh sách vào template
        'active_tab': 'saved',
    }
    return render(request, 'vanbandi/transfer_collaborators.html', context)


# ===================================================================
# D. HÀM CHUYỂN LÃNH ĐẠO (transfer_leader) - CẦN THIẾT LẬP TƯƠNG TỰ
# ===================================================================
# Trong vbdieuhanh/views.py
# CHỈNH SỬA VIEWS.PY DỰA TRÊN LOGIC FORM THIẾU CỦA BẠN
def transfer_leader(request, pk):
    document = get_object_or_404(DocumentOut, pk=pk)
    leader_list = Employee.objects.filter(Position__in=['Lãnh đạo', 'Ban giám đốc']).order_by('EmployeeName')

    if request.method == 'POST':
        # 1. LẤY DỮ LIỆU TỪ POST VÀ FILES
        leader_pk = request.POST.get('leader_pk')
        note = request.POST.get('note')
        uploaded_file = request.FILES.get('File')  # Lấy file từ request.FILES

        # 2. KIỂM TRA ĐIỀU KIỆN TỐI THIỂU
        if leader_pk and uploaded_file:  # Đảm bảo có cả người nhận và file
            leader_employee = get_object_or_404(Employee, pk=leader_pk)

            # --- TẠO BẢN GHI CHUYỂN XỬ LÝ (DocumentTransferOut) ---
            # Bạn cần tạo DocumentTransferOut ở đây (tôi giả định Sender là người dùng hiện tại)
            sender = getattr(request.user, 'employee', None) or Employee.objects.first()

            # (Bạn cần import DocumentTransferOut ở đầu file views.py)
            # from .models import DocumentTransferOut

            # TẠO MỘT BẢN GHI CHUYỂN XỬ LÝ ĐỂ LƯU FILE VÀ NOTE
            DocumentTransferOut.objects.create(
                document=document,
                sender=sender,
                receiver=leader_employee,
                role='Lãnh đạo',  # Hoặc 'Xử lý chính' tùy định nghĩa
                note=note,
                File=uploaded_file,
                status='Đang xử lý'  # Hoặc 'Chờ phê duyệt'
            )

            # --- CẬP NHẬT TRẠNG THÁI VĂN BẢN GỐC ---
            document.status = 'Chờ Lãnh Đạo'
            document.current_processor = leader_employee
            document.save()

            return redirect('process_out_pending')
        else:
            # Nếu thiếu dữ liệu (ví dụ: chưa chọn file hoặc người nhận)
            # Bạn có thể thêm thông báo lỗi ở đây
            messages.error(request, "Vui lòng chọn Lãnh đạo nhận và đính kèm File văn bản (*)")

    context = {
        'document': document,
        'leader_list': leader_list,
    }
    return render(request, 'vanbandi/transfer_leader.html', context)


@login_required
def reply_document_out(request, pk):
    document = get_object_or_404(DocumentOut, pk=pk)
    current_user = request.user

    # Lọc danh sách UserProfile (Giữ nguyên, vì bạn đã lọc đúng)
    try:
        possible_receivers = UserProfile.objects.filter(
            user__is_active=True  # Chỉ lọc những tài khoản đang hoạt động
        ).exclude(
            user=current_user  # Loại trừ chính người gửi hiện tại
        ).select_related('user').order_by('user__last_name', 'user__first_name')  # Sắp xếp theo tên

    except Exception as e:
        print(f"Lỗi khi lọc người dùng: {e}")
        possible_receivers = UserProfile.objects.none()

        # KHỞI TẠO receiver_id_value cho POST thất bại hoặc GET
    receiver_id_value = request.POST.get('receiver') if request.method == 'POST' else None

    if request.method == 'POST':
        reply_content = request.POST.get('reply_content')
        receiver_id = request.POST.get('receiver') # ID này là UserProfile PK

        # 1. LẤY ĐỐI TƯỢNG NGƯỜI NHẬN (UserProfile)
        try:
            receiver_profile = UserProfile.objects.get(pk=receiver_id)
        except UserProfile.DoesNotExist:
            messages.error(request, 'Người nhận không hợp lệ hoặc không tồn tại.')
            return redirect('reply_document_out', pk=document.pk)

        # 2. LẤY ĐỐI TƯỢNG NGƯỜI GỬI (UserProfile)
        # Giả định UserProfile có liên kết ngược là user, hoặc bạn có thể dùng một trường liên kết:
        try:
            sender_profile = UserProfile.objects.get(user=current_user)
        except UserProfile.DoesNotExist:
             messages.error(request, 'Lỗi: Không tìm thấy hồ sơ người gửi (UserProfile).')
             return redirect('reply_document_out', pk=document.pk)

        attachment = request.FILES.get('attachment')

        # 3. Tạo và lưu đối tượng DocumentReplyOut (LƯU UserProfile objects)
        DocumentReplyOut.objects.create(
            document=document,
            sender=sender_profile,
            receiver=receiver_profile,
            content=reply_content,
            File=attachment
        )
        messages.success(request, 'Phản hồi/Xử lý văn bản đã được gửi thành công!')
        return redirect('reply_document_out', pk=document.pk)

    # Lấy lịch sử phản hồi để hiển thị (cho GET request)
    # Cần select_related('sender__user', 'receiver__user') để truy cập tên trong template
    feedback_history = DocumentReplyOut.objects.filter(document=document).select_related('sender__user', 'receiver__user').order_by('created_at')

    context = {
        'document': document,
        'possible_receivers': possible_receivers,
        'feedback_history': feedback_history,
    }

    return render(request, 'vanbandi/reply_document_out.html', context)

@login_required
def detail_document_out_approved(request, pk):
    """
    Hiển thị chi tiết một văn bản đi và xác định quyền hạn xử lý/phản hồi, cập nhật
    """
    document = get_object_or_404(DocumentOut, pk=pk)
    user_profile = getattr(request.user, 'userprofile', None)

    # Khởi tạo vai trò người dùng hiện tại
    user_role = user_profile.role.lower() if user_profile and user_profile.role else ''

    # --- 1. Tính toán Quyền hạn (Đã cập nhật theo yêu cầu mới) ---

    # Quyền Cập nhật (Nút Cập nhật): Chỉ Nhân viên VÀ Trưởng phòng
    ROLES_ALLOWED_TO_UPDATE = ['nhanvien', 'truongphong']
    is_authorized_to_update = user_role in ROLES_ALLOWED_TO_UPDATE

    # Quyền Chuyển xử lý (Nút Chuyển xử lý): Chỉ Trưởng phòng VÀ Ban Giám đốc
    ROLES_ALLOWED_TO_TRANSFER = ['truongphong', 'bangiamdoc']
    is_authorized_to_transfer = user_role in ROLES_ALLOWED_TO_TRANSFER

    # Quyền Phản hồi/Xử lý (Theo logic cũ của bạn)
    ROLES_ALLOWED_TO_REPLY = ['truongphong', 'bangiamdoc']
    is_authorized_to_reply = user_role in ROLES_ALLOWED_TO_REPLY

    # --- 2. Lấy lịch sử chuyển xử lý ---
    try:
        # Giữ nguyên logic này, đảm bảo documenttransfer_set là tên liên kết ngược đúng
        transfers = document.documenttransfer_set.all().order_by('-transfer_date')
    except AttributeError:
        transfers = []

    # --- 3. Chuẩn bị Context ---
    context = {
        'document': document,
        'user_profile': user_profile,
        'transfers': transfers,

        # CÁC BIẾN QUYỀN MỚI ĐÃ ĐƯỢC TÍNH TOÁN
        'is_authorized_to_update': is_authorized_to_update,
        'is_authorized_to_transfer': is_authorized_to_transfer,
        'is_authorized_to_reply': is_authorized_to_reply,
    }

    return render(request, 'vanbandi/detail_document_out_approved.html', context)

@login_required
def process_out_approved(request):
    # Lấy danh sách văn bản đi có trạng thái là 'Đã duyệt'
    documents = DocumentOut.objects.filter(Status3='Đã duyệt').order_by('-IssuedDate')

    context = {
        'documents': documents,
        'active_tab': 'approved',  # Đặt tên tab là 'approved' để nút được active
    }

    # Giả định template chung cho các tab là 'outgoing.html' (dựa trên cấu trúc file của bạn)
    # Nếu template này là 'outgoing.html', hãy đổi tên tệp của bạn:
    return render(request, 'vanbandi/process_out_approved.html', context)


# Giả sử view function của bạn là detail_document_out
# Vui lòng thay thế tên hàm nếu cần thiết
def detail_document_out(request, pk):
    document = get_object_or_404(DocumentOut, pk=pk)

    # 1. KIỂM TRA VAI TRÒ
    is_bangiamdoc = False
    if request.user.is_authenticated:
        try:
            # KIỂM TRA ĐÚNG TÊN TRƯỜNG VÀ GIÁ TRỊ VAI TRÒ
            if hasattr(request.user, 'userprofile') and request.user.userprofile.role == 'bangiamdoc':
                is_bangiamdoc = True
        except Exception:
            pass

    # 2. KIỂM TRA TRẠNG THÁI VĂN BẢN
    # RẤT QUAN TRỌNG: Phải sử dụng giá trị chính xác được định nghĩa trong models.py
    # Ví dụ: nếu trong models.py bạn định nghĩa là ('C', 'Chờ Duyệt'), thì giá trị cần kiểm tra là 'C'
    TRANG_THAI_CHO_DUYET = 'Chờ xử lý'  # <-- THAY THẾ GIÁ TRỊ NÀY CHO CHÍNH XÁC

    # Nút Duyệt chỉ hiện khi là Ban Giám Đốc VÀ văn bản đang ở trạng thái chờ duyệt
    can_approve = is_bangiamdoc and (document.Status3 == TRANG_THAI_CHO_DUYET)

    context = {
        'document': document,
        'can_approve': can_approve,
    }

    return render(request, 'vanbandi/detail_document_out.html', context)

@login_required
@require_POST
def approve_document_out(request, pk):
    # 1. Kiểm tra quyền Ban Giám Đốc
    if not (hasattr(request.user, 'userprofile') and request.user.userprofile.role == 'bangiamdoc'):
        messages.error(request, "Bạn không có quyền duyệt văn bản này.")
        return redirect('detail_document_out', pk=pk)

    document = get_object_or_404(DocumentOut, pk=pk)

    # Nếu văn bản đã duyệt rồi thì không làm gì cả
    if document.Status3 == 'Đã duyệt' or document.Status3 == 'PendingNum':
        messages.warning(request, "Văn bản đã được duyệt hoặc đang chờ cấp số.")
        # Chuyển thẳng đến bước chuyển giao nếu đã duyệt
        return redirect('transfer_to_assign_symbol', pk=pk)

    try:
        with transaction.atomic():
            # 2. CẬP NHẬT TRẠNG THÁI DUYỆT (Bước của Ban Giám Đốc)
            document.Status3 = 'Đã duyệt'
            document.Signer = request.user.get_full_name() or request.user.username
            document.save()

            messages.success(request, f"Văn bản '{document.Abstract}' đã được Ban Giám Đốc duyệt thành công. Chuẩn bị chuyển sang cấp số.")

            # 3. KÍCH HOẠT QUÁ TRÌNH CHUYỂN GIAO CHO VĂN THƯ CẤP SỐ
            # CHUYỂN HƯỚNG SANG view 'transfer_to_assign_symbol' VÀ TRUYỀN pk
            # View này sẽ thực hiện logic cập nhật Status3 từ 'Đã duyệt' sang 'PendingNum'
            return redirect('transfer_to_assign_symbol', pk=pk)

    except Exception as e:
        messages.error(request, f"Lỗi xảy ra trong quá trình duyệt: {e}")
        return redirect('detail_document_out', pk=pk)

# Văn bản nội bộ
def is_van_thu(user):
    return user.groups.filter(name='Văn thư').exists()


def role_context(request):
    """
    Thêm biến is_van_thu_role vào context của tất cả các template.
    """
    is_van_thu = False
    if request.user.is_authenticated:
        # Thay thế bằng logic kiểm tra vai trò thực tế của bạn
        # Ví dụ: kiểm tra Group, UserProfile, hay Role field
        # Giả sử: request.user.userprofile.role == 'VanThu'
        # Hoặc: request.user.groups.filter(name='VanThu').exists()

        # *** Bạn cần thay thế dòng này bằng logic kiểm tra vai trò hiện tại ***
        is_van_thu = request.user.groups.filter(name='VanThu').exists()

    return {
        'is_van_thu_role': is_van_thu
    }


def get_current_employee(request):
    if not request.user.is_authenticated:
        return None

    try:
        return Employee.objects.get(user=request.user)
    except Employee.DoesNotExist:
        print("DEBUG: Không tìm thấy Employee liên kết với User.")
        return None
    except Exception as e:
        print(f"DEBUG: Lỗi khi truy vấn Employee: {e}")
        return None


# --- AJAX VÀ TRA CỨU ---
def ajax_search_van_ban(request):
    keyword = request.GET.get('keyword', '')
    page = int(request.GET.get('page', 1))
    per_page = int(request.GET.get('per_page', 10))

    queryset = VanBanNoiBo.objects.filter(trang_thai='da_cap_so').order_by('-ngay_ban_hanh')

    if keyword:
        queryset = queryset.filter(
            Q(so_ky_hieu__icontains=keyword) |
            Q(trich_yeu__icontains=keyword)
        )

    paginator = Paginator(queryset, per_page)
    try:
        page_obj = paginator.page(page)
    except:
        page_obj = paginator.page(paginator.num_pages)

    data_list = []
    for vb in page_obj.object_list:
        data_list.append({
            'id': vb.id,
            'so_ky_hieu': vb.so_ky_hieu,
            'trich_yeu': vb.trich_yeu,
            'file_name': vb.file_dinh_kem.name.split('/')[-1] if vb.file_dinh_kem else 'Không có file',
            'ngay_ban_hanh': vb.ngay_ban_hanh.strftime("%d/%m/%Y"),
        })

    response_data = {
        'data': data_list,
        'total_count': paginator.count,
        'page': page_obj.number,
        'per_page': per_page
    }
    return JsonResponse(response_data)


def vb_noi_bo_da_nhan_view(request):
    # 1. Lấy UserProfile của người dùng hiện tại
    current_user_profile = None
    try:
        current_user_profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        # Nếu không có UserProfile, người dùng không nhận được văn bản nào.
        messages.error(request, "Không tìm thấy hồ sơ người dùng (UserProfile).")
        return redirect('vanthu_home') # Hoặc một trang lỗi thích hợp
    # 2. Truy vấn queryset: Lọc theo UserProfile đã nhận được
    # Sử dụng select_related để tối ưu việc truy cập van_ban và người gửi ban đầu (user trong UserProfile)
    queryset = VanBanXuLy.objects.filter(
        nguoi_nhan=current_user_profile # SỬA: Lọc bằng đối tượng UserProfile
    ).select_related('van_ban', 'van_ban__nguoi_gui', 'nguoi_nhan__user')

    sorted_queryset = sorted(queryset, key=lambda x: x.ngay_nhan)

    documents_map = {}
    for vb_xuly in sorted_queryset:
        vanban_id = vb_xuly.van_ban_id
        documents_map[vanban_id] = vb_xuly

    documents_received = list(documents_map.values())

    so_hieu_filter = request.GET.get('so_hieu')
    trich_yeu_filter = request.GET.get('trich_yeu')
    cap_do_filter = request.GET.get('cap_do')
    ngay_nhan_start = request.GET.get('ngay_nhan_start')
    ngay_nhan_end = request.GET.get('ngay_nhan_end')

    def parse_date(date_string):
        if date_string:
            try:
                return datetime.strptime(date_string, '%Y-%m-%d').date()
            except ValueError:
                return None
        return None

    start_date = parse_date(ngay_nhan_start)
    end_date = parse_date(ngay_nhan_end)

    documents_filtered = []

    for vb_xuly in documents_received:
        vb = vb_xuly.van_ban

        if so_hieu_filter and so_hieu_filter.lower() not in (vb.so_hieu or '').lower():
            continue

        if trich_yeu_filter and trich_yeu_filter.lower() not in (vb.trich_yeu or '').lower():
            continue

        if cap_do_filter and cap_do_filter != vb.cap_do:
            continue

        ngay_nhan_vb = vb_xuly.ngay_nhan.date()

        if start_date and ngay_nhan_vb < start_date:
            continue

        if end_date and ngay_nhan_vb > end_date:
            continue

        documents_filtered.append(vb_xuly)

    documents_received = documents_filtered
    documents_received.sort(key=lambda x: x.ngay_nhan, reverse=True)

    is_van_thu = False
    if request.user.is_authenticated:
        # Cách 1: Kiểm tra người dùng có thuộc Group 'VanThu' không (Cách phổ biến & linh hoạt)
        try:
            is_van_thu = request.user.groups.filter(name='Văn thư').exists()
        except Exception:
            # Xử lý nếu người dùng chưa có Group, hoặc không tìm thấy Group
            pass

    context = {
        'page_title': "VĂN BẢN NỘI BỘ ĐÃ NHẬN",
        'documents_received': documents_received,
        'is_van_thu_role': is_van_thu,
    }

    return render(request, 'vanbannoibo/list_da_nhan.html', context)


def vb_noi_bo_cap_so_view(request):
    active_tab = request.GET.get('status', 'cho_cap_so')
    base_queryset = VanBanNoiBo.objects.all().order_by('-ngay_gui')
    search_query = Q()

    so_hieu_filter = request.GET.get('so_hieu')
    if so_hieu_filter:
        search_query &= Q(so_hieu__icontains=so_hieu_filter)

    cap_do_filter = request.GET.get('cap_do')
    if cap_do_filter:
        search_query &= Q(cap_do=cap_do_filter)

    ngay_gui_start = request.GET.get('ngay_gui_start')
    ngay_gui_end = request.GET.get('ngay_gui_end')

    def parse_date(date_string, is_end=False):
        if date_string:
            try:
                dt_obj = datetime.strptime(date_string, '%Y-%m-%d')
                if is_end:
                    return dt_obj + timedelta(days=1)
                return dt_obj
            except ValueError:
                return None
        return None

    start_date = parse_date(ngay_gui_start)
    end_date = parse_date(ngay_gui_end, is_end=True)

    if start_date:
        search_query &= Q(ngay_gui__gte=start_date)

    if end_date:
        search_query &= Q(ngay_gui__lt=end_date)

    if active_tab == 'cho_cap_so':
        documents_filtered = base_queryset.filter(trang_thai='cho_cap_so').filter(search_query)
    elif active_tab == 'da_cap_so':
        documents_filtered = base_queryset.filter(trang_thai='da_cap_so').filter(search_query)
    else:
        documents_filtered = base_queryset.filter(trang_thai='cho_cap_so').filter(search_query)
        active_tab = 'cho_cap_so'

    is_van_thu = False
    if request.user.is_authenticated:
        # Cách 1: Kiểm tra người dùng có thuộc Group 'VanThu' không (Cách phổ biến & linh hoạt)
        try:
            is_van_thu = request.user.groups.filter(name='Văn thư').exists()
        except Exception:
            # Xử lý nếu người dùng chưa có Group, hoặc không tìm thấy Group
            pass

    context = {
        'page_title': "CẤP SỐ VĂN BẢN NỘI BỘ",
        'documents': documents_filtered,
        'active_tab': active_tab,
        'is_van_thu_role': is_van_thu,
    }

    return render(request, 'vanbannoibo/list_cap_so.html', context)


def vb_noi_bo_gui_moi_new(request):
    # Khôi phục lại logic kiểm tra vai trò Văn thư và Profile
    # Đảm bảo bạn đã import các hàm/model cần thiết (is_van_thu, UserProfile, v.v.)
    is_van_thu_role = is_van_thu(request.user)  # Giả định is_van_thu đã được định nghĩa

    # Logic kiểm tra Profile (giữ nguyên nếu bạn có sử dụng)
    try:
        # Nếu có sử dụng UserProfile
        current_profile = request.user.userprofile
    except AttributeError:
        # Xử lý nếu UserProfile không tồn tại
        pass
    except Exception:
        messages.error(request, "Không tìm thấy hồ sơ người dùng để gửi văn bản.")
        # Thay thế 'vanthu_home' bằng URL hợp lý
        # return redirect('vanthu_home')
        pass
        # Kết thúc logic kiểm tra Profile

    if request.method == 'POST':
        form = VanBanNoiBoForm(request.POST, request.FILES)
        action = request.POST.get('action')  # Lấy giá trị action từ nút bấm

        if form.is_valid():
            with transaction.atomic():
                new_doc = form.save(commit=False)
                new_doc.nguoi_gui = request.user

                # 1. HÀNH ĐỘNG CHUYỂN XỬ LÝ
                if action == 'chuyen_xu_ly':
                    # Trạng thái nên là DANG_SOAN_THAO trước khi chuyển đến trang Phân công
                    new_doc.trang_thai = 'DANG_SOAN_THAO'
                    new_doc.save()
                    form.save_m2m()

                    messages.info(request,
                                  f"Văn bản '{new_doc.trich_yeu}' đã được tạo. Vui lòng phân công xử lý.")
                    # Chuyển hướng đến trang phân công
                    return redirect('transfer_internal', document_id=new_doc.id)

                # 2. HÀNH ĐỘNG CHUYỂN VĂN THƯ CẤP SỐ
                elif action == 'cap_so':
                    new_doc.trang_thai = 'cho_cap_so'
                    new_doc.save()
                    form.save_m2m()
                    messages.success(request, "Văn bản đã được gửi thành công đến Văn thư để cấp số.")

                    # Chuyển hướng đến danh sách đang chờ cấp số
                    return redirect(reverse('vb_noi_bo_da_gui_view') + '?status=cho_cap_so')

                # 🌟 3. HÀNH ĐỘNG LƯU NHÁP (ĐÃ TÁCH RIÊNG VÀ SỬA LỖI CHUYỂN HƯỚNG)
                elif action == 'luu_nhap':
                    new_doc.trang_thai = 'DANG_SOAN_THAO'
                    new_doc.save()
                    form.save_m2m()
                    messages.success(request, f"Văn bản '{new_doc.trich_yeu}' đã được lưu nháp.")

                    # Chuyển hướng TỐI ƯU đến danh sách bản nháp
                    return redirect(reverse('vb_noi_bo_da_gui_view') + '?status=dang_soan_thao')

                # Khối else xử lý các hành động không xác định (Mặc định: Lưu nháp)
                else:
                    new_doc.trang_thai = 'DANG_SOAN_THAO'
                    new_doc.save()
                    form.save_m2m()
                    messages.success(request, f"Văn bản '{new_doc.trich_yeu}' đã được lưu nháp (mặc định).")
                    return redirect(reverse('vb_noi_bo_da_gui_view') + '?status=dang_soan_thao')
        else:
            print("LỖI VALIDATION FORM:", form.errors)
            messages.error(request, "Vui lòng kiểm tra lại các trường thông tin bắt buộc.")
    else:
        form = VanBanNoiBoForm()

    # Lọc lại is_van_thu_role cho GET request, nếu cần
    if request.user.is_authenticated and not is_van_thu_role:
        try:
            is_van_thu_role = request.user.groups.filter(name='Văn thư').exists()
        except Exception:
            pass

    all_vanban = VanBanNoiBo.objects.filter(trang_thai='da_cap_so').order_by('-ngay_gui')

    context = {
        'form': form,
        'all_vanban': all_vanban,
        'is_van_thu_role': is_van_thu_role,
    }
    return render(request, 'vanbannoibo/gui_vanbannoibo.html', context)


@user_passes_test(is_van_thu)
def vb_noi_bo_cap_so_detail_view(request, pk):
    vanban = get_object_or_404(VanBanNoiBo, pk=pk)

    # Đã sửa: Sử dụng forms.ModelForm đã import
    class CapSoForm(forms.ModelForm):
        class Meta:
            model = VanBanNoiBo
            fields = ['so_hieu']
            widgets = {
                'so_hieu': forms.TextInput(
                    attrs={'class': 'form-control', 'placeholder': 'Nhập Số ký hiệu chính thức'}),
            }
            labels = {
                'so_hieu': 'Số Ký Hiệu Văn Bản',
            }

    if request.method == 'POST':
        form = CapSoForm(request.POST, instance=vanban)

        if form.is_valid():
            action = request.POST.get('action')

            if action == 'cap_so':
                form.save()
                vanban.trang_thai = 'da_cap_so'
                vanban.save()
                messages.success(request, f"Đã cấp số '{vanban.so_hieu}' cho văn bản thành công.")
                return redirect(reverse('vb_noi_bo_cap_so') + '?status=da_cap_so')

            elif action == 'tra_ve':
                vanban.trang_thai = 'tra_lai'
                vanban.save()
                messages.warning(request, "Đã trả lại văn bản cho người gửi để chỉnh sửa.")
                return redirect(reverse('vb_noi_bo_cap_so') + '?status=cho_cap_so')

    else:
        form = CapSoForm(instance=vanban)

    qua_trinh_xu_ly_mock = [
        {'nguoi_nhan': vanban.nguoi_gui.get_full_name() or vanban.nguoi_gui.username, 'ngay_gui': vanban.ngay_gui,
         'trang_thai': 'Đã gửi', 'ngay_xem': 'N/A', 'y_kien': 'Khởi tạo văn bản'},
    ]

    context = {
        'page_title': "CHI TIẾT VĂN BẢN CHỜ CẤP SỐ",
        'vanban': vanban,
        'form': form,
        'qua_trinh_xu_ly': qua_trinh_xu_ly_mock,
    }

    return render(request, 'vanbannoibo/detail_cap_so.html', context)


def transfer_internal_document(request, document_id):
    vanban = get_object_or_404(VanBanNoiBo, pk=document_id)

    is_sender = (vanban.nguoi_gui == request.user)

    current_user_profile = None
    try:
        current_user_profile = UserProfile.objects.get(user=request.user)
        # LƯU Ý: is_receiver kiểm tra VanBanXuLy.nguoi_nhan (UserProfile)
        is_receiver = VanBanXuLy.objects.filter(van_ban=vanban, nguoi_nhan=current_user_profile).exists()
    except UserProfile.DoesNotExist:
        is_receiver = False

    if not (is_sender or is_receiver):
        messages.error(request, "Bạn không có quyền phân công xử lý văn bản này.")
        return redirect('vb_noi_bo_da_gui_view')

    # Lấy thông tin Employee của người gửi hiện tại
    sender_employee = get_current_employee(request)

    context = {
        'page_title': "PHÂN CÔNG XỬ LÝ VĂN BẢN NỘI BỘ",
        'vanban': vanban,
    }

    if request.method == 'POST':
        form = InternalTransferForm(request.POST, request.FILES, user=request.user)

        if form.is_valid():
            nguoi_nhan_list = form.cleaned_data['nguoi_nhan']
            han_xu_ly = form.cleaned_data['han_xu_ly']
            noi_dung_xu_ly = form.cleaned_data.get('noi_dung_xu_ly', '')
            uploaded_file = form.cleaned_data.get('file')

            if not nguoi_nhan_list:
                messages.warning(request, "Vui lòng chọn ít nhất một người nhận.")
                context['form'] = form
                return render(request, 'vanbannoibo/transfer_internal_form.html', context)

            else:
                with transaction.atomic():
                    for user_profile in nguoi_nhan_list:  # Lưu ý: user_profile là đối tượng UserProfile
                        # LƯU Ý: Nếu VanBanXuLy.nguoi_nhan là User, bạn cần dùng user_profile.user
                        VanBanXuLy.objects.get_or_create(
                            van_ban=vanban,
                            nguoi_nhan=user_profile,  # Giữ nguyên logic cũ của bạn
                            defaults={'han_xu_ly': han_xu_ly, 'trang_thai_xu_ly': 'chua_xem'}
                        )

                    if sender_employee:
                        DocumentTransferInternal.objects.create(
                            document_id=vanban.id,
                            sender=sender_employee,
                            role=form.cleaned_data.get('role', 'Phối hợp'),
                            note=noi_dung_xu_ly,
                        )

                    vanban.trang_thai = 'da_chuyen_xu_ly'
                    vanban.save()

                    if is_receiver:
                        vb_xuly_current_user = VanBanXuLy.objects.filter(van_ban=vanban,
                                                                         nguoi_nhan=request.user).first()
                        if vb_xuly_current_user:
                            vb_xuly_current_user.trang_thai_xu_ly = 'da_chuyen_xu_ly'
                            vb_xuly_current_user.save()

                messages.success(request, f"Đã phân công xử lý văn bản '{vanban.trich_yeu}' thành công.")
                return redirect(reverse('vb_noi_bo_da_gui_view') + '?status=da_chuyen_xu_ly')

        else:
            print("LỖI FORM PHÂN CÔNG XỬ LÝ:", form.errors.as_data())
            context['form'] = form
            messages.error(request, "Vui lòng kiểm tra lại thông tin phân công xử lý.")
            return render(request, 'vanbannoibo/transfer_internal_form.html', context)

    else:
        form = InternalTransferForm(user=request.user)

    context['form'] = form
    return render(request, 'vanbannoibo/transfer_internal_form.html', context)


def vb_noi_bo_chi_tiet_van_thu(request, document_id):
    document = get_object_or_404(VanBanNoiBo, pk=document_id)

    context = {
        'document': document,
        'page_title': "CHI TIẾT VĂN BẢN NỘI BỘ",
    }
    return render(request, 'vanbannoibo/chi_tiet_xu_ly_van_thu.html', context)


def vb_noi_bo_tra_ve(request, document_id):
    document = get_object_or_404(VanBanNoiBo, pk=document_id)

    if request.method == 'POST':
        document.trang_thai = 'tra_lai'
        document.save()

        messages.warning(request, f"Đã trả lại văn bản '{document.trich_yeu}' cho người gửi để chỉnh sửa.")

        # Tên URL: 'vb_noi_bo_cap_so'
        return redirect(reverse('vb_noi_bo_cap_so') + '?status=cho_cap_so')

    return redirect('vb_noi_bo_chi_tiet_van_thu', document_id=document.pk)


def vb_noi_bo_cap_so(request, document_id):
    document = get_object_or_404(VanBanNoiBo, pk=document_id)

    if request.method == 'POST':
        form = CapSoVanBanForm(request.POST, instance=document)

        if form.is_valid():
            cap_so_doc = form.save(commit=False)

            cap_so_doc.trang_thai = 'da_cap_so'
            cap_so_doc.ngay_gui = timezone.now()

            cap_so_doc.save()

            messages.success(request, f"Đã cấp số ký hiệu '{cap_so_doc.so_hieu}' thành công.")
            return redirect(reverse('vb_noi_bo_cap_so') + '?status=da_cap_so')

        else:
            print("==============================================")
            print("LỖI FORM CẤP SỐ (kiểm tra trong terminal):")
            print(form.errors.as_data())
            print("==============================================")

            messages.error(request, "Vui lòng kiểm tra lại thông tin cấp số. Form không hợp lệ.")

    else:
        form = CapSoVanBanForm(instance=document)

    context = {
        'form': form,
        'document': document,
        'page_title': "CẤP SỐ VĂN BẢN NỘI BỘ",

    }
    return render(request, 'vanbannoibo/cap_so_van_ban.html', context)


def vb_noi_bo_chi_tiet_nhan(request, document_id):
    # 1. Lấy UserProfile của người dùng hiện tại
    current_user_profile = None
    try:
        current_user_profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        messages.error(request, "Không tìm thấy hồ sơ người dùng (UserProfile).")
        return redirect('vanthu_home')

    # 2. Truy vấn chi tiết bản ghi xử lý (VanBanXuLy)
    # Lọc theo van_ban_id và người_nhan (UserProfile)
    vb_xuly = get_object_or_404(
        VanBanXuLy.objects.select_related('van_ban'), # Tối ưu truy vấn
        van_ban_id=document_id,
        nguoi_nhan=current_user_profile # SỬA: Lọc bằng đối tượng UserProfile
    )

    if vb_xuly.trang_thai_xu_ly == 'chua_xem':
        vb_xuly.trang_thai_xu_ly = 'da_xem'
        vb_xuly.save()

    context = {
        'vb_xuly': vb_xuly,
        'document': vb_xuly.van_ban,
        'page_title': "CHI TIẾT VĂN BẢN NỘI BỘ ĐÃ NHẬN",
    }
    return render(request, 'vanbannoibo/chi_tiet_nhan_van_ban.html', context)


@require_POST
@login_required
def vb_noi_bo_xoa(request, pk):
    # Sử dụng try/except để xử lý trường hợp đối tượng đã bị xóa
    try:
        document = VanBanNoiBo.objects.get(pk=pk)
    except VanBanNoiBo.DoesNotExist:
        # Nếu không tìm thấy, thông báo và chuyển hướng về trang danh sách
        messages.error(request, "Văn bản này không tồn tại hoặc đã bị xóa.")
        return redirect('vb_noi_bo_da_gui_view')

    # Kiểm tra quyền (logic đã có của bạn)
    if document.nguoi_gui != request.user and not request.user.is_superuser:
        messages.error(request, "Bạn không có quyền xóa văn bản này.")
        return redirect('vb_noi_bo_da_gui_view')

    # Xử lý xóa (chỉ khi là POST, được đảm bảo bởi @require_POST)
    document.delete()
    messages.success(request, f"Đã xóa vĩnh viễn văn bản '{document.trich_yeu}' thành công.")
    return redirect('vb_noi_bo_da_gui_view')

# Lưu ý: Bạn cần import decorator require_POST:
# from django.views.decorators.http import require_POST


@login_required
def vb_noi_bo_da_gui_view(request):
    # Lấy các tham số lọc từ request.GET
    active_tab = request.GET.get('status',
                                 'dang_soan_thao').lower()  # Nên đặt mặc định là 'dang_soan_thao' hoặc 'tat_ca'
    search_date_from = request.GET.get('search_date_from')
    search_date_to = request.GET.get('search_date_to')
    search_so_hieu = request.GET.get('search_so_hieu')
    search_trich_yeu = request.GET.get('search_trich_yeu')
    search_cap_do = request.GET.get('search_cap_do')
    search_status_filter = request.GET.get('search_status')

    current_employee = get_current_employee(request)
    forwarded_doc_ids = []
    if current_employee:
        # Lấy ID các văn bản mà người dùng này đã CHUYỂN đi
        forwarded_doc_ids = DocumentTransferInternal.objects.filter(
            sender=current_employee
        ).values_list('document_id', flat=True).distinct()

    # 1. KHỞI TẠO QUERYSET GỐC: Tất cả văn bản người dùng hiện tại đã gửi
    base_query_sender = VanBanNoiBo.objects.filter(nguoi_gui=request.user)

    # 2. XÂY DỰNG BỘ LỌC TỔNG HỢP (search_query)
    search_query = Q()

    if search_so_hieu:
        search_query &= Q(so_hieu__icontains=search_so_hieu)

    if search_trich_yeu:
        search_query &= Q(trich_yeu__icontains=search_trich_yeu)

    if search_cap_do and search_cap_do != '':
        search_query &= Q(cap_do=search_cap_do)

    # Áp dụng bộ lọc trạng thái chỉ cho tab 'tat_ca'
    if active_tab == 'tat_ca' and search_status_filter:
        search_query &= Q(trang_thai=search_status_filter)

    # 3. ÁP DỤNG CÁC BỘ LỌC CHUNG VÀ BỘ LỌC NGÀY LÊN QUERYSET GỐC
    documents_filtered = base_query_sender.filter(search_query)

    # 🎯 FIX LỖI UNBOUNDLOCALERROR BẰNG CÁCH ÁP DỤNG BỘ LỌC NGÀY VÀO ĐÂY
    if search_date_from:
        documents_filtered = documents_filtered.filter(ngay_gui__date__gte=search_date_from)

    if search_date_to:
        documents_filtered = documents_filtered.filter(ngay_gui__date__lte=search_date_to)

    # =========================================================================
    # 4. LỌC THEO TAB (TRẠNG THÁI CỦA TAB)
    # =========================================================================

    if active_tab == 'tat_ca':
        # documents_filtered đã được tính toán ở trên, bao gồm cả search_status_filter
        # Không cần lọc thêm, chỉ cần sắp xếp
        pass

    elif active_tab == 'dang_soan_thao':
        documents_filtered = documents_filtered.filter(trang_thai='DANG_SOAN_THAO')

    elif active_tab == 'cho_cap_so':
        documents_filtered = documents_filtered.filter(trang_thai='cho_cap_so')

    elif active_tab == 'da_chuyen_xu_ly':
        # Áp dụng bộ lọc cho cả người gửi văn bản đó hoặc người chuyển tiếp nó
        documents_filtered = documents_filtered.filter(
            Q(trang_thai='da_chuyen_xu_ly') | Q(id__in=forwarded_doc_ids)
        ).distinct()

    elif active_tab == 'da_cap_so':
        documents_filtered = documents_filtered.filter(trang_thai='da_cap_so')

    elif active_tab == 'tra_lai':
        documents_filtered = documents_filtered.filter(trang_thai='tra_lai')

    # 6. MẶC ĐỊNH (Nếu active_tab không hợp lệ)
    else:
        documents_filtered = documents_filtered.filter(trang_thai='dang_soan_thao')
        active_tab = 'dang_soan_thao'

    # Sắp xếp kết quả cuối cùng
    documents_filtered = documents_filtered.order_by('-ngay_gui')

    # Lấy vai trò Văn thư
    is_van_thu = request.user.groups.filter(name='Văn thư').exists() if request.user.is_authenticated else False

    # Giả định cap_do_choices được định nghĩa ở đâu đó
    cap_do_choices = [
        ('BT', 'Bình thường'),
        ('KT', 'Khẩn'),
        ('HT', 'Hỏa tốc'),
    ]

    context = {
        'page_title': "VĂN BẢN NỘI BỘ ĐÃ GỬI",
        'documents': documents_filtered,
        'active_tab': active_tab,
        'search_so_hieu': search_so_hieu or '',
        'search_trich_yeu': search_trich_yeu or '',
        'search_cap_do': search_cap_do or '',
        'search_status': search_status_filter or '',
        'search_date_from': search_date_from or '',  # <-- Truyền giá trị vào context
        'search_date_to': search_date_to or '',  # <-- Truyền giá trị vào context
        'cap_do_choices': cap_do_choices,
        'is_van_thu_role': is_van_thu,
    }

    return render(request, 'vanbannoibo/list_da_gui.html', context)


@login_required
def vb_noi_bo_chi_tiet_gui(request, pk):
    """
    Hiển thị chi tiết văn bản nội bộ đã được người dùng hiện tại gửi.
    Sử dụng Model VanBanNoiBo và tên trường tiếng Việt.
    """
    # 1. Tìm văn bản theo ID (pk)
    # 2. Đảm bảo văn bản đó được gửi bởi request.user
    document = get_object_or_404(
        # SỬA: Dùng Model VanBanNoiBo
        VanBanNoiBo,
        pk=pk,
        # SỬA: Dùng tên trường tiếng Việt: nguoi_gui
        nguoi_gui=request.user
    )

    context = {
        'document': document,
        'title': "Chi tiết Văn bản nội bộ đã gửi",
    }
    # Template vb_noi_bo_chi_tiet_gui.html sẽ cần sử dụng document.trich_yeu, document.so_hieu, v.v.
    return render(request, 'vanbannoibo/vb_noi_bo_chi_tiet_gui.html', context)


@login_required
def vb_noi_bo_da_nhan_view(request):
    # Lấy người dùng hiện tại (là đối tượng User)
    current_user = request.user

    # --- ĐÃ SỬA LỖI VALUEERROR: Chuyển User thành UserProfile ---

    # Do lỗi "Must be 'UserProfile' instance" xảy ra, trường nguoi_nhan
    # phải là ForeignKey/OneToOneField tới UserProfile.
    try:
        # Lấy đối tượng UserProfile liên kết với User.
        # (Giả định tên liên kết ngược là 'userprofile' - tên mặc định)
        current_profile = current_user.userprofile
    except AttributeError:
        # Xử lý trường hợp không tìm thấy UserProfile (Chưa tạo hoặc tên liên kết sai)
        current_profile = None
    except Exception as e:
        # Xử lý các lỗi khác (ví dụ: UserProfile Model chưa được import)
        print(f"Lỗi khi truy cập UserProfile: {e}")
        current_profile = None

    if current_profile:
        # KHỞI TẠO QUERYSET BẰNG UserProfile (Đây là fix chính)
        queryset = VanBanXuLy.objects.filter(
            nguoi_nhan=current_profile
        ).select_related('van_ban', 'van_ban__nguoi_gui')
    else:
        # Nếu không có profile, không có văn bản nào để hiển thị
        queryset = VanBanXuLy.objects.none()

        # Khởi tạo Q object để xây dựng bộ lọc
    search_query = Q()

    # --- 1. XỬ LÝ LỌC TRÊN TRƯỜNG VAN BAN NỘI BỘ (VanBanNoiBo Model) ---

    # Lọc Số ký hiệu
    so_hieu_filter = request.GET.get('so_hieu')
    if so_hieu_filter:
        search_query &= Q(van_ban__so_hieu__icontains=so_hieu_filter)

    # Lọc Trích yếu
    trich_yeu_filter = request.GET.get('trich_yeu')
    if trich_yeu_filter:
        search_query &= Q(van_ban__trich_yeu__icontains=trich_yeu_filter)

    # Lọc Cấp độ
    cap_do_filter = request.GET.get('cap_do')
    if cap_do_filter:
        search_query &= Q(van_ban__cap_do=cap_do_filter)

    # --- 2. XỬ LÝ LỌC TRÊN TRƯỜNG VAN BAN XỬ LÝ (VanBanXuLy Model) ---

    # Lọc Trạng thái xem
    trang_thai_xem_filter = request.GET.get('trang_thai_xem')

    if trang_thai_xem_filter == 'chua_xem':
        search_query &= Q(trang_thai_xu_ly='chua_xem')

    elif trang_thai_xem_filter == 'da_xem':
        search_query &= ~Q(trang_thai_xu_ly='chua_xem')

    # Lọc Ngày nhận (date range)
    ngay_nhan_start = request.GET.get('ngay_nhan_start')
    ngay_nhan_end = request.GET.get('ngay_nhan_end')

    def parse_date(date_string, is_end=False):
        if date_string:
            try:
                dt_obj = datetime.strptime(date_string, '%Y-%m-%d')
                if is_end:
                    return dt_obj + timedelta(days=1)
                return dt_obj
            except ValueError:
                return None
        return None

    start_datetime = parse_date(ngay_nhan_start)
    end_datetime = parse_date(ngay_nhan_end, is_end=True)

    if start_datetime:
        search_query &= Q(ngay_nhan__gte=start_datetime)

    if end_datetime:
        search_query &= Q(ngay_nhan__lt=end_datetime)

    # --- 3. ÁP DỤNG LỌC VÀ SẮP XẾP ---

    # Áp dụng tất cả các bộ lọc Q() vào queryset (chỉ filter nếu queryset không rỗng)
    if queryset.exists() or not (
            start_datetime or end_datetime or so_hieu_filter or trich_yeu_filter or cap_do_filter or trang_thai_xem_filter):
        documents_received = queryset.filter(search_query).order_by('-ngay_nhan')
    else:
        # Trả về rỗng nếu queryset ban đầu đã rỗng (current_profile=None)
        documents_received = queryset

        # --- 4. CHUẨN BỊ CONTEXT VÀ RENDER ---

    cap_do_choices = [
        ('BT', 'Bình thường'),
        ('KT', 'Khẩn'),
        ('HT', 'Hỏa tốc'),
    ]

    is_van_thu = False
    if request.user.is_authenticated:
        # Cách 1: Kiểm tra người dùng có thuộc Group 'VanThu' không
        try:
            is_van_thu = request.user.groups.filter(name='Văn thư').exists()
        except Exception:
            pass


    context = {
        'page_title': "VĂN BẢN NỘI BỘ ĐÃ NHẬN",
        'documents_received': documents_received,
        'cap_do_choices': cap_do_choices,

        # Truyền lại các giá trị tìm kiếm
        'so_hieu': so_hieu_filter or '',
        'trich_yeu': trich_yeu_filter or '',
        'cap_do': cap_do_filter or '',
        'ngay_nhan_start': ngay_nhan_start or '',
        'ngay_nhan_end': ngay_nhan_end or '',
        'trang_thai_xem': trang_thai_xem_filter or '',
        'is_van_thu_role': is_van_thu,
    }

    return render(request, 'vanbannoibo/list_da_nhan.html', context)


@login_required
def vb_noi_bo_chinh_sua_view(request, document_id):
    vanban = get_object_or_404(VanBanNoiBo, pk=document_id)

    # 1. Kiểm tra trạng thái và quyền
    if vanban.trang_thai != 'DANG_SOAN_THAO' and vanban.trang_thai != 'tra_lai':
        messages.error(request, "Chỉ có thể chỉnh sửa văn bản ở trạng thái Bản nháp hoặc Trả lại.")
        return redirect('vb_noi_bo_da_gui_view')

    if vanban.nguoi_gui != request.user:
        messages.error(request, "Bạn không có quyền chỉnh sửa văn bản này.")
        return redirect('vb_noi_bo_da_gui_view')

    if request.method == 'POST':
        form = VanBanNoiBoForm(request.POST, request.FILES, instance=vanban)
        action = request.POST.get('action')

        if form.is_valid():
            with transaction.atomic():
                vanban_obj = form.save(commit=False)

                # --- XỬ LÝ CÁC HÀNH ĐỘNG KHÁC NHAU ---

                if action == 'save':
                    # 1. LƯU CHỈNH SỬA
                    vanban_obj.trang_thai = 'DANG_SOAN_THAO'
                    vanban_obj.save()
                    messages.success(request,
                                     "Đã lưu chỉnh sửa văn bản nội bộ thành công. Văn bản đã chuyển về tab 'Bản nháp'.")

                    # 🎯 KHẮC PHỤC LỖI TYPEERROR: Sử dụng reverse để tạo chuỗi URL
                    target_url = reverse('vb_noi_bo_da_gui_view') + '?status=dang_soan_thao'
                    return redirect(target_url)

                elif action == 'transfer_vanthu':
                    # 2. CHUYỂN VĂN THƯ CẤP SỐ (Trạng thái chuyển sang 'cho_cap_so')
                    vanban_obj.trang_thai = 'cho_cap_so'
                    vanban_obj.save()
                    messages.success(request,
                                     "Đã gửi văn bản đến Văn thư để cấp số thành công. Văn bản đã chuyển sang tab 'VBNB chờ cấp số'.")

                    # 🎯 KHẮC PHỤC LỖI TYPEERROR
                    target_url = reverse('vb_noi_bo_da_gui_view') + '?status=cho_cap_so'
                    return redirect(target_url)

                elif action == 'transfer_xuly':
                    # 3. CHUYỂN XỬ LÝ (Chuyển hướng đến view phân công xử lý)
                    vanban_obj.save()
                    messages.info(request, "Văn bản đã được lưu. Vui lòng chọn người nhận xử lý.")
                    return redirect('transfer_internal', document_id=document_id)

                else:
                    # Mặc định
                    vanban_obj.trang_thai = 'DANG_SOAN_THAO'
                    vanban_obj.save()
                    messages.success(request, "Đã lưu chỉnh sửa văn bản nội bộ thành công.")

                    # 🎯 KHẮC PHỤC LỖI TYPEERROR
                    target_url = reverse('vb_noi_bo_da_gui_view') + '?status=dang_soan_thao'
                    return redirect(target_url)

        else:
            # Form không hợp lệ
            messages.error(request, "Lỗi dữ liệu: Vui lòng kiểm tra lại thông tin văn bản.")

    else:
        # GET request
        form = VanBanNoiBoForm(instance=vanban)

    context = {
        'page_title': "CHỈNH SỬA VĂN BẢN NỘI BỘ",
        'vanban': vanban,
        'form': form,
    }

    return render(request, 'vanbannoibo/vb_noi_bo_chinh_sua.html', context)

# Thống kê
def thong_ke_view(request):
    """
    Thực hiện thống kê văn bản (Đến, Đi, Nội bộ) theo phòng ban, khoảng thời gian
    và chuẩn bị dữ liệu cho Biểu đồ.
    """
    # --- 1. LẤY TỔNG SỐ VĂN BẢN (Không lọc, Dùng cho Stat Card) ---
    # Sử dụng DocumentOut mới thay thế cho total_vb_di
    total_vb_di = DocumentOut.objects.count()
    total_vb_den = DocumentIncome.objects.count()
    total_vb_noi_bo = VanBanNoiBo.objects.count()

    # Tổng Văn bản (Stat Card)
    total_all_vb = total_vb_di + total_vb_den + total_vb_noi_bo

    # --- 2. XỬ LÝ BỘ LỌC (Filter) ---
    phong_ban_filter_id = request.GET.get('phong_ban')
    ngay_start = request.GET.get('ngay_start')
    ngay_end = request.GET.get('ngay_end')

    # Kiểm tra xem có bất kỳ bộ lọc nào được áp dụng không
    is_filtered = bool(phong_ban_filter_id or ngay_start or ngay_end)

    # Filter cho Văn bản Nội bộ (Dùng trường ngay_gui)
    date_filter = Q()

    def parse_date(date_string, is_end=False):
        if date_string:
            try:
                # Đảm bảo format ngày tháng đúng là YYYY-MM-DD
                dt_obj = datetime.strptime(date_string, '%Y-%m-%d')
                if is_end:
                    # Lọc ngày kết thúc sẽ bao gồm cả ngày đó (nhỏ hơn ngày tiếp theo)
                    return dt_obj + timedelta(days=1)
                # Trường ngay_gui là DateTimeField, nên dùng ngày đầu tiên của ngày
                return dt_obj
            except ValueError:
                return None
        return None

    start_date = parse_date(ngay_start)
    end_date = parse_date(ngay_end, is_end=True)

    if start_date:
        date_filter &= Q(ngay_gui__gte=start_date)
    if end_date:
        date_filter &= Q(ngay_gui__lt=end_date)  # Lấy đến 23:59:59 của ngay_end

    # --- 3. THỐNG KÊ CHI TIẾT THEO PHÒNG BAN VÀ BỘ LỌC ---
    all_departments = Department.objects.all().order_by('DepartmentName')
    thong_ke_data = []

    # 3.1. Xác định đối tượng Department cần lọc nếu có filter ID
    department_object_to_filter = None
    if phong_ban_filter_id:
        try:
            # Lấy đối tượng DepartmentID
            department_object_to_filter = Department.objects.get(DepartmentID=phong_ban_filter_id)
        except Department.DoesNotExist:
            phong_ban_filter_id = None
        except Exception:
            phong_ban_filter_id = None

    # Biến để tính tổng vb đến/đi đã lọc (vì không thể lọc theo phòng ban)
    total_filtered_vb_den_global = 0
    total_filtered_vb_di_global = 0

    # 3.2. Tính tổng VB Đến/Đi theo ngày (nếu có lọc ngày) cho mục đích biểu đồ/tổng lọc
    # VB ĐẾN: Dùng IssuedDate
    income_date_filter = Q()
    if start_date:
        # Nếu start_date tồn tại, lấy ngày (IssuedDate là DateField)
        income_date_filter &= Q(IssuedDate__gte=start_date.date())
    if end_date:
        # IssuedDate <= ngay_end (vì parse_date cho end_date là ngày tiếp theo)
        income_date_filter &= Q(IssuedDate__lt=end_date.date())

    # VB ĐI: Dùng IssuedDate
    out_date_filter = income_date_filter  # Văn bản đi cũng dùng IssuedDate

    # --- BỔ SUNG: TRUY VẤN VĂN BẢN ĐẾN THEO PHÒNG BAN NGƯỜI KÝ DUYỆT ---
    vb_den_by_signer_dept = DocumentIncome.objects.filter(
        income_date_filter
    ).filter(
        # Bắt buộc phải có người ký duyệt và phòng ban
        Signer__isnull=False,
        Signer__department__isnull=False,
        Signer__department__gt=''  # Đảm bảo không phải chuỗi rỗng
    ).values(
        # Nhóm theo tên phòng ban của Người ký duyệt (là trường CharField trong UserProfile)
        'Signer__department'
    ).annotate(
        count=Count('DocumentIncomeID')
    ).order_by('Signer__department')

    # Chuyển kết quả sang dictionary để dễ tra cứu theo tên phòng ban (Charfield)
    vb_den_stats_map = {item['Signer__department']: item['count'] for item in vb_den_by_signer_dept}
    # ----------------------------------------------------------------------

    if is_filtered:
        total_filtered_vb_den_global = DocumentIncome.objects.filter(income_date_filter).count()
        total_filtered_vb_di_global = DocumentOut.objects.filter(out_date_filter).count()
    else:
        # Nếu không lọc, dùng tổng từ Stat Card
        total_filtered_vb_den_global = total_vb_den
        total_filtered_vb_di_global = total_vb_di

    for dept in all_departments:
        # 3.3. Nếu có lọc phòng ban ID và phòng ban hiện tại không phải là phòng ban được chọn, bỏ qua
        if phong_ban_filter_id and dept != department_object_to_filter:
            continue

        # Văn bản ĐẾN: Lấy số lượng từ thống kê theo Người ký duyệt
        # Sử dụng DepartmentName của mô hình Department để tra cứu trong map
        vb_den_count = vb_den_stats_map.get(dept.DepartmentName, 0)

        # Văn bản ĐI: TẠM THỜI Gán count = 0 trong bảng chi tiết
        # Vì DocumentOut không có ForeignKey trực tiếp tới Department
        vb_di_count = 0

        # Văn bản NỘI BỘ (Chỉ đếm các VB Nội bộ được ban hành bởi phòng ban này)
        current_dept_filter = date_filter
        # Áp dụng lọc theo Department (ForeignKey)
        current_dept_filter &= Q(phong_ban_ban_hanh=dept)

        vb_noi_bo_count = VanBanNoiBo.objects.filter(current_dept_filter).count()

        # Chỉ thêm vào bảng nếu có dữ liệu HOẶC đang trong chế độ lọc để người dùng thấy kết quả lọc
        if vb_di_count > 0 or vb_den_count > 0 or vb_noi_bo_count > 0 or is_filtered:
            thong_ke_data.append({
                'phong_ban': dept.DepartmentName,
                'vb_den': vb_den_count,
                'vb_di': vb_di_count,
                'vb_noi_bo': vb_noi_bo_count,
            })

    # Tính tổng các cột trong danh sách thong_ke_data đã được lọc (dùng cho tổng CỘNG BẢNG)
    total_table_vb_di = sum(item['vb_di'] for item in thong_ke_data)
    total_table_vb_den = sum(item['vb_den'] for item in thong_ke_data)
    total_table_vb_noi_bo = sum(item['vb_noi_bo'] for item in thong_ke_data)

    # --- 4. CẬP NHẬT DỮ LIỆU CHO BIỂU ĐỒ TRÒN (Phân bổ chung) ---
    # Sử dụng tổng đã lọc/tổng chung (total_filtered_vb_x_global) cho biểu đồ tròn
    total_filtered_vb_di = total_filtered_vb_di_global
    total_filtered_vb_den = total_filtered_vb_den_global
    total_filtered_vb_noi_bo = total_table_vb_noi_bo  # Dùng tổng từ bảng chi tiết (luôn luôn đúng)

    # --- 5. TÍNH TOÁN DỮ LIỆU CHO BIỂU ĐỒ ĐƯỜNG (Chỉ dùng VB Nội bộ) ---

    # 5.1. Xác định năm cần thống kê (Ưu tiên năm trong filter ngày bắt đầu)
    if start_date:
        year_to_filter = start_date.year
    else:
        # Nếu không có ngày bắt đầu, lấy năm hiện tại
        year_to_filter = timezone.now().year

    # 5.2. Khởi tạo các điều kiện lọc theo Năm (cho Văn bản Nội bộ)
    monthly_noi_bo_filter = Q(ngay_gui__year=year_to_filter)

    # 5.3. Thêm điều kiện lọc theo Phòng ban (Nếu có)
    if department_object_to_filter:
        monthly_noi_bo_filter &= Q(phong_ban_ban_hanh=department_object_to_filter)

    # 5.4. Tính tổng Văn bản Nội bộ theo tháng
    vb_noi_bo_by_month = VanBanNoiBo.objects.filter(
        monthly_noi_bo_filter
    ).annotate(
        month=ExtractMonth('ngay_gui')
    ).values('month').annotate(count=Count('pk')).order_by('month')

    # 5.5. Kết hợp dữ liệu lại thành 12 tháng
    monthly_data = {month: 0 for month in range(1, 13)}

    for item in vb_noi_bo_by_month:
        monthly_data[item['month']] += item['count']

    # Chuyển thành danh sách để gửi sang template
    monthly_counts = [monthly_data[month] for month in range(1, 13)]

    # --- 6. CONTEXT VÀ RENDER ---

    context = {
        # Dữ liệu cho Stat Card (Tổng chung hệ thống)
        'total_vb_di': total_vb_di,
        'total_vb_den': total_vb_den,
        'total_vb_noi_bo': total_vb_noi_bo,
        'total_all_vb': total_all_vb,

        # Dữ liệu cho Bảng Chi tiết
        'thong_ke_data': thong_ke_data,
        'total_table_vb_di': total_table_vb_di,
        'total_table_vb_den': total_table_vb_den,
        'total_table_vb_noi_bo': total_table_vb_noi_bo,

        'all_departments': all_departments,

        # Dữ liệu Filter
        'selected_phong_ban': phong_ban_filter_id,
        'selected_ngay_start': ngay_start,
        'selected_ngay_end': ngay_end,

        # Dữ liệu cho Biểu đồ Đường
        'monthly_counts': monthly_counts,
        'year_to_filter': year_to_filter,

        # Dữ liệu cho Biểu đồ Tròn (Phân bổ chung/Đã lọc)
        'total_filtered_vb_di': total_filtered_vb_di,
        'total_filtered_vb_den': total_filtered_vb_den,
        'total_filtered_vb_noi_bo': total_filtered_vb_noi_bo,
        'is_filtered': is_filtered,  # Biến kiểm tra có lọc hay không
    }

    return render(request, 'thong_ke.html', context)

