from django.apps import AppConfig


class VbdieuhanhConfig(AppConfig):
   default_auto_field = 'django.db.models.BigAutoField'
   name = 'vbdieuhanh'


   # THÊM PHƯƠNG THỨC READY() ĐỂ KẾT NỐI SIGNALS
   def ready(self: 'VbdieuhanhConfig') -> None:
       import vbdieuhanh.signals # noqa
