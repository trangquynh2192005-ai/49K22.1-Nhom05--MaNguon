from django.db.models.signals import post_save
from django.contrib.auth.models import User
from django.dispatch import receiver
from .models import UserProfile  # Import model Profile vừa tạo




# Hàm này sẽ được gọi sau khi một đối tượng User được lưu vào CSDL
@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
   # 'instance' là đối tượng User vừa được tạo/cập nhật


   if created:
       # Nếu User được tạo mới (created=True), tạo một đối tượng UserProfile liên kết
       UserProfile.objects.create(user=instance)


   # Nếu User đã tồn tại (created=False), đảm bảo Profile cũng được lưu lại (save)
   # Dùng try-except để phòng trường hợp User tồn tại trước khi Profile được tạo
   try:
       instance.userprofile.save()
   except UserProfile.DoesNotExist:
       # Xử lý nếu profile chưa tồn tại (chỉ xảy ra với các user cũ)
       UserProfile.objects.create(user=instance)
