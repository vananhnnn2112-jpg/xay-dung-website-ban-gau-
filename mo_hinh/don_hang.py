from co_so_du_lieu.ket_noi_database import db
from datetime import datetime

class GioHang(db.Model):
    __tablename__ = 'gio_hang'
    __table_args__ = {'extend_existing': True}
    
    id = db.Column(db.Integer, primary_key=True)
    nguoi_dung_id = db.Column(db.Integer, db.ForeignKey('nguoi_dung.id'), nullable=False)
    bien_the_san_pham_id = db.Column(db.Integer, db.ForeignKey('bien_the_san_pham.id'), nullable=False)
    dich_vu_id = db.Column(db.Integer, db.ForeignKey('dich_vu_qua_tang.id'), nullable=True)  # Liên kết dịch vụ quà tặng
    so_luong = db.Column(db.Integer, nullable=False, default=1)
    ngay_them = db.Column(db.DateTime, default=datetime.utcnow)

    # Thiết lập mối quan hệ rõ ràng, tránh trùng lặp backref
    bien_the = db.relationship('BienTheSanPham', backref=db.backref('gio_hang_items', lazy=True, cascade='all, delete-orphan'))
    dich_vu = db.relationship('DichVuQuaTang', backref=db.backref('gio_hang_items', lazy=True))


class DonHang(db.Model):
    __tablename__ = 'don_hang'
    __table_args__ = {'extend_existing': True}
    
    id = db.Column(db.Integer, primary_key=True)
    ma_don_hang = db.Column(db.String(50), unique=True, nullable=False)
    nguoi_dung_id = db.Column(db.Integer, db.ForeignKey('nguoi_dung.id'), nullable=False)
    
    # Thông tin giao nhận và dịch vụ kèm theo
    ten_nguoi_nhan = db.Column(db.String(150), nullable=False)
    so_dien_thoai_nhan = db.Column(db.String(20), nullable=False)
    dia_chi_giao_hang = db.Column(db.Text, nullable=False)
    ten_nguoi_gui = db.Column(db.String(150))  # Phục vụ dịch vụ quà tặng / thiệp chúc mừng
    
    # Quản lý mã giảm giá (Voucher)
    giam_gia = db.Column(db.Numeric(12, 2), default=0.0)         # Số tiền được giảm từ mã voucher
    ma_voucher_su_dung = db.Column(db.String(50), nullable=True) # Mã voucher đã dùng cho đơn hàng này
    
    # Thanh toán và trạng thái đơn hàng
    tong_tien = db.Column(db.Numeric(12, 2), nullable=False)
    phuong_thuc_thanh_toan = db.Column(db.String(50), nullable=False)  # 'cod' hoặc 'banking'
    trang_thai_thanh_toan = db.Column(db.String(50), default='Chưa thanh toán')  # 'Chưa thanh toán', 'Đã thanh toán'
    trang_thai_don_hang = db.Column(db.String(50), default='Chờ xác nhận')       # 'Chờ xác nhận', 'Đang giao', 'Hoàn thành', 'Đã hủy'
    ngay_tao = db.Column(db.DateTime, default=datetime.utcnow)

    # Quan hệ tới chi tiết đơn hàng
    chi_tiet = db.relationship('ChiTietDonHang', backref='don_hang_rel', lazy=True, cascade='all, delete-orphan')


class ChiTietDonHang(db.Model):
    __tablename__ = 'chi_tiet_don_hang'
    __table_args__ = {'extend_existing': True}
    
    id = db.Column(db.Integer, primary_key=True)
    don_hang_id = db.Column(db.Integer, db.ForeignKey('don_hang.id'), nullable=False)
    bien_the_san_pham_id = db.Column(db.Integer, db.ForeignKey('bien_the_san_pham.id'), nullable=False)
    dich_vu_id = db.Column(db.Integer, db.ForeignKey('dich_vu_qua_tang.id'), nullable=True)  # Lưu dịch vụ vào chi tiết đơn hàng
    so_luong = db.Column(db.Integer, nullable=False)
    don_gia = db.Column(db.Numeric(12, 2), nullable=False)  # Giá sản phẩm + giá dịch vụ tại thời điểm đặt hàng

    # Thiết lập mối quan hệ
    bien_the = db.relationship('BienTheSanPham', backref=db.backref('chi_tiet_items', lazy=True))
    dich_vu = db.relationship('DichVuQuaTang', backref=db.backref('chi_tiet_items', lazy=True))