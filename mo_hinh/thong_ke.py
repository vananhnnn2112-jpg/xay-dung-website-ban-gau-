from co_so_du_lieu.ket_noi_database import db
from datetime import datetime

class LichSuKho(db.Model):
    __tablename__ = 'lich_su_kho'
    __table_args__ = {'extend_existing': True}
    
    id = db.Column(db.Integer, primary_key=True)
    bien_the_san_pham_id = db.Column(db.Integer, db.ForeignKey('bien_the_san_pham.id'), nullable=False)
    loai_giao_dich = db.Column(db.String(50), nullable=False)  # 'Nhập kho', 'Xuất kho', 'Điều chỉnh'
    so_luong_thay_doi = db.Column(db.Integer, nullable=False)
    so_luong_ton_sau_cung = db.Column(db.Integer, nullable=False)
    ghi_chu = db.Column(db.Text)
    ngay_tao = db.Column(db.DateTime, default=datetime.utcnow)
    nhan_vien_id = db.Column(db.Integer, db.ForeignKey('nguoi_dung.id'))

    # Thiết lập mối quan hệ
    bien_the = db.relationship('BienTheSanPham', backref='lich_su_kho', lazy=True)


class CanHaoTonKho(db.Model):  # Hoặc CanhBaoTonKho tùy theo tên bảng thực tế trong phpMyAdmin của bạn
    __tablename__ = 'canh_bao_ton_kho'
    __table_args__ = {'extend_existing': True}
    
    id = db.Column(db.Integer, primary_key=True)
    bien_the_san_pham_id = db.Column(db.Integer, db.ForeignKey('bien_the_san_pham.id'), nullable=False)
    so_luong_hien_tai = db.Column(db.Integer, nullable=False)
    nguong_toi_thieu = db.Column(db.Integer, default=5, nullable=False)
    trang_thai_canh_bao = db.Column(db.String(50), default='Chưa xử lý')  # 'Chưa xử lý', 'Đã xử lý'
    ngay_tao = db.Column(db.DateTime, default=datetime.utcnow)

    bien_the = db.relationship('BienTheSanPham', backref='canh_bao_kho', lazy=True)


class KhuyenMai(db.Model):
    __tablename__ = 'khuyen_mai'
    __table_args__ = {'extend_existing': True}
    
    id = db.Column(db.Integer, primary_key=True)
    ma_code = db.Column(db.String(50), unique=True, nullable=False)
    ten_chuong_trinh = db.Column(db.String(150), nullable=False)
    phan_tram_giam = db.Column(db.Numeric(5, 2))  # Giảm theo %
    so_tien_giam = db.Column(db.Numeric(10, 2))   # Hoặc giảm số tiền trực tiếp
    ngay_bat_dau = db.Column(db.DateTime)
    ngay_ket_thuc = db.Column(db.DateTime)
    trang_thai = db.Column(db.Boolean, default=True)


class ThongKeDoanhThu(db.Model):
    __tablename__ = 'thong_ke_doanh_thu'
    __table_args__ = {'extend_existing': True}
    
    id = db.Column(db.Integer, primary_key=True)
    ngay_thong_ke = db.Column(db.Date, unique=True, nullable=False)
    tong_so_don = db.Column(db.Integer, default=0)
    tong_doanh_thu = db.Column(db.Numeric(12, 2), default=0.00)
    loi_nhuan_uoc_tinh = db.Column(db.Numeric(12, 2), default=0.00)
    ngay_cap_nhat = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)