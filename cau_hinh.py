import os

class CauHinhCoSoDuLieu:
    """Lớp cấu hình cơ sở dữ liệu và bảo mật chung"""
    
    # Bật/tắt tính năng tracking thay đổi của SQLAlchemy
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Khóa bí mật cho ứng dụng Flask (dùng cho session, flash message,...)
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'do-an-co-so-nganh-phan-mem-gaubong-2026'
    
    # Chuỗi kết nối đến MySQL trên XAMPP với database 'teddy_store'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'mysql+pymysql://root:vananh2005@localhost:3306/teddy_store?charset=utf8mb4'


class CauHinhPhatTrien(CauHinhCoSoDuLieu):
    """Cấu hình dành riêng cho môi trường phát triển (Development)"""
    DEBUG = True


class CauHinhSanXuat(CauHinhCoSoDuLieu):
    """Cấu hình dành riêng cho môi trường triển khai thực tế (Production)"""
    DEBUG = False


# Từ điển cấu hình để gọi linh hoạt trong ung_dung.py
config = {
    'development': CauHinhPhatTrien,
    'production': CauHinhSanXuat,
    'default': CauHinhPhatTrien
}