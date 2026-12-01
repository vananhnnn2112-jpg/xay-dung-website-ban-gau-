from co_so_du_lieu.ket_noi_database import db
from datetime import datetime

class NguoiDung(db.Model):
    __tablename__ = 'nguoi_dung'
    __table_args__ = {'extend_existing': True}  # Giúp tránh lỗi trùng lặp metadata nếu load lại model
    
    id = db.Column(db.Integer, primary_key=True)
    ten_dang_nhap = db.Column(db.String(100), unique=True, nullable=False)
    mat_khau = db.Column(db.String(255), nullable=False)  # Lưu mật khẩu đã mã hóa (ví dụ dùng Bcrypt)
    ho_ten = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    so_dien_thoai = db.Column(db.String(20))
    
    # Phân quyền vai trò: 'Admin', 'NhanVien', 'KhachHang'
    vai_tro = db.Column(db.String(50), default='KhachHang', nullable=False)
    
    # Quản lý tích điểm dành riêng cho khách hàng thân thiết
    diem_tich_luy = db.Column(db.Integer, default=0)
    
    # Trạng thái tài khoản: True (Hoạt động), False (Bị khóa)
    trang_thai = db.Column(db.Boolean, default=True)
    ngay_tao = db.Column(db.DateTime, default=datetime.utcnow)

    # Mối quan hệ 1-nhiều với sổ địa chỉ giao hàng của người dùng
    so_dia_chi = db.relationship('SoDiaChi', backref='nguoi_dung', lazy=True, cascade='all, delete-orphan')


class SoDiaChi(db.Model):
    __tablename__ = 'so_dia_chi'
    __table_args__ = {'extend_existing': True}
    
    id = db.Column(db.Integer, primary_key=True)
    nguoi_dung_id = db.Column(db.Integer, db.ForeignKey('nguoi_dung.id'), nullable=False)
    ten_nguoi_nhan = db.Column(db.String(150), nullable=False)
    so_dien_thoai = db.Column(db.String(20), nullable=False)
    dia_chi_chi_tiet = db.Column(db.Text, nullable=False)  # Số nhà, đường, phường/xã, quận/huyện, tỉnh/thành phố
    la_mac_dinh = db.Column(db.Boolean, default=False)     # Đánh dấu địa chỉ giao hàng mặc định