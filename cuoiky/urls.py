from django.contrib import admin
from django.urls import path, include
from vbdieuhanh import views
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),

# Đăng nhập
    path('accounts/login/',
        auth_views.LoginView.as_view(template_name='login.html'),
        # Sửa LoginView thành auth_views.LoginView và chỉ định template
        name='login'),

   # INCLUDE các URL xác thực còn lại (logout, password change) dưới namespace 'accounts'
    path(
       "accounts/", include(
           ("django.contrib.auth.urls", "auth"),
           namespace="accounts"
       )
    ),

   # Khai báo các URL Password Reset theo cấu hình tài liệu
    path(
       "accounts/password_reset/done/",
       auth_views.PasswordResetDoneView.as_view(),  # Sử dụng auth_views
       name="password_reset_done",
    ),
    path(
       "accounts/reset/done/",
       auth_views.PasswordResetCompleteView.as_view(),  # Sử dụng auth_views
       name="password_reset_complete",
    ),

# Trang chủ
    path('role-redirect/', views.role_based_redirect, name='role_redirect'),
    path('vanthu_home/', views.vanthu_home, name='vanthu_home'),
    path('bangiamdoc_home/', views.bangiamdoc_home, name='bangiamdoc_home'),
    path('nhanvien_home/', views.nhanvien_home, name='nhanvien_home'),
    path('truongphong_home/', views.truongphong_home, name='truongphong_home'),
    path('login/', views.login, name='login'),

# Thông tin nhân viên
    path('thongtinnhanvien/', views.thongtinnhanvien, name='thongtinnhanvien'),

# Quản lý
    path('them-nhan-vien/', views.them_nhan_vien, name='them_nhan_vien'),
    path('them-phong-ban/', views.them_phong_ban, name='them_phong_ban'),
    path('them-loai/', views.them_loai, name='them_loai'),
    path('sua-nhan-vien/<str:pk>/', views.edit_employee, name='employee_edit'),
    path('xoa-nhan-vien/<str:pk>/', views.delete_employee, name='employee_delete'),

# Văn bản đến
    path("themvanbanden/", views.incoming_documents, name="incoming_documents"),
    path('vanbanden/list', views.document_income_list, name='document_income_list'),
    path('api/vanbanden/', views.get_filtered_documents, name='get_filtered_documents_api'),
    path('themvanbanden/<int:pk>/phanhoi/', views.reply_document_income, name='reply_document_income'),
    path('luu_tam/', views.draft_income_list, name='draft_income_list'),
    path('luu_tam/<int:pk>/sua', views.draft_income_detail, name='draft_income_detail'),
    path('luu_tam/<int:pk>/chuyen_lanh_dao_duyet/', views.publish_draft_income, name='publish_draft_income'),
    path('duyetvanbanden/', views.duyet_van_ban_den, name='duyet_van_ban_den'),
    path('duyet_van_ban_den/<int:pk>/', views.duyet_van_ban_den_detail, name='duyet_van_ban_den_detail'),
    path('chuyen_xu_ly/<int:pk>/', views.transfer_document_income, name='transfer_document_income'),
    path('chi_tiet_van_ban_den/<int:pk>/', views.detail_document_income, name='detail_document_income'),
    path('duyet_van_ban_den/<int:pk>/tralaivanthu/', views.tra_lai_van_thu, name='tra_lai_van_thu'),
    path('van_ban_den/<int:pk>/detail_router/', views.document_income_detail_router, name='document_income_detail_router'),



# Văn bản đi
    #path('outgoing/book/', views.outgoing_document_book, name='outgoing_document_book'),
    path('vanbandi/<int:document_id>/xuly/', views.process_document_out, name='process_document_out'),
    path('vanbandi/tao-moi/', views.create_document_out, name='create_document_out'),
    path('assign/out/', views.assign_symbol_out, name='assign_symbol_out'),
    path('danh-sach-da-cap-so/', views.document_out_published_list_view, name='document_out_published_list'),
    path('assign/detail/<int:doc_id>/', views.detail_assign_symbol, name='detail_assign_symbol'),
    path('assign/form/<int:doc_id>/', views.document_out_assign_symbol, name='document_out_assign_symbol'),
    # 1. Tất cả văn bản đi (saved_outgoing.html)
    path('vanbandi/xuly/tatca/', views.saved_outgoing, name='process_out_saved'),
    path('vanbandi/process/detail/<int:pk>/', views.detail_document_out, name='detail_document_out'),
    path('document/out/<int:pk>/update/', views.update_document_out, name='update_document_out'),
    path('documents/out/transfer/assign_symbol/<int:pk>/', views.transfer_to_assign_symbol,
         name='transfer_to_assign_symbol'),
    path('vanbandi/transfer/collaborators/<int:pk>/', views.transfer_collaborators, name='transfer_collaborators'),
    path('transfer_secretary/<int:pk>/', views.transfer_secretary, name='transfer_secretary'),
    path('document/out/<int:pk>/transfer/leader/', views.transfer_leader, name='transfer_leader'),
    #path('document/out/<int:pk>/released_detail/', views.released_document_detail, name='released_document_detail'),
    # 2. VB chờ xử lý (pending_outgoing.html) - Thường là trang mặc định
    path('vanbandi/xuly/choxuly/', views.pending_outgoing, name='process_out_pending'),
    path('document/out/detail/<int:pk>/', views.detail_document_out_approved, name='detail_document_out_approved'),
    path('vanbandi/xuly/', views.pending_outgoing, name='process_out_default'),  # Trang mặc định
    # 3. VB đã xử lý (processed_outgoing.html)
    #path('vanbandi/xuly/daxuly/', views.processed_outgoing, name='process_out_processed'),
    # 4. VB chờ phát hành (pending_release_outgoing.html)
    # 5. VB đã phát hành (released_outgoing.html)
    path('vanbandi/xuly/daphathanh/', views.released_outgoing, name='process_out_released'),
    path('vanbandi/xuly/daduyet/', views.process_out_approved, name='process_out_approved'),
    path('vanbandi/duyet/<int:pk>/', views.approve_document_out, name='approve_document_out'),
    path('reply/<int:pk>/', views.reply_document_out, name='reply_document_out'),
    path('themvanbandi/<int:pk>/chuyenxuly/', views.transfer_document_out, name='transfer_document_out'),
    #path('documents/out/approve/<int:pk>/', views.approve_document_out, name='approve_document_out'),



# Văn bản nội bộ
    path('vb-noi-bo/da-nhan/', views.vb_noi_bo_da_nhan_view, name='vb_noi_bo_da_nhan'),
    path('vb-noi-bo/da-gui/', views.vb_noi_bo_da_gui_view, name='vb_noi_bo_da_gui_view'),
    path('vb-noi-bo/gui-moi/', views.vb_noi_bo_gui_moi_new, name='vb_noi_bo_gui_moi_new'),
    path('transfer/<int:document_id>/', views.transfer_internal_document, name='transfer_internal'),
    path('vb-noi-bo/cap-so/<int:document_id>/', views.vb_noi_bo_cap_so, name='vb_noi_bo_cap_so'),
    # Giữ lại các đường dẫn khác
    path('vb-noi-bo/transfer/<int:document_id>/', views.transfer_internal_document, name='transfer_internal'),
    path('vb-noi-bo/chi-tiet-xu-ly/<int:document_id>/', views.vb_noi_bo_chi_tiet_van_thu,
         name='vb_noi_bo_chi_tiet_van_thu'),
    path('vb-noi-bo/tra-ve/<int:document_id>/', views.vb_noi_bo_tra_ve, name='vb_noi_bo_tra_ve'),
    path('vb-noi-bo/chi-tiet-nhan/<int:document_id>/', views.vb_noi_bo_chi_tiet_nhan, name='vb_noi_bo_chi_tiet_nhan'),
    path('vb-noi-bo/xoa/<int:pk>/', views.vb_noi_bo_xoa, name='vb_noi_bo_xoa'),
    path('vb-noi-bo/chi-tiet-gui/<int:pk>/', views.vb_noi_bo_chi_tiet_gui, name='vb_noi_bo_chi_tiet_gui'),
    path('vanbannoibo/chinh-sua/<int:document_id>/', views.vb_noi_bo_chinh_sua_view, name='vb_noi_bo_chinh_sua'),
    path('vb-noi-bo/cap-so/detail/<int:pk>/', views.vb_noi_bo_cap_so_detail_view, name='vb_noi_bo_cap_so_detail'),
    path('vb-noi-bo/cap-so/list/', views.vb_noi_bo_cap_so_view, name='vb_noi_bo_cap_so'),

# Thống kê
    path('thong-ke/', views.thong_ke_view, name='thong_ke'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)