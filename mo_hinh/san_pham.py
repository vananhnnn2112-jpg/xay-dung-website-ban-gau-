from co_so_du_lieu.ket_noi_database import db
from datetime import datetime

class DanhMuc(db.Model):
    __tablename__ = 'danh_muc'
    __table_args__ = {'extend_existing': True}
    
    id = db.Column(db.Integer, primary_key=True)
    ten_danh_muc = db.Column(db.String(150), nullable=False, unique=True)
    mo_ta = db.Column(db.Text)
    
    # Mối quan hệ 1-nhiều với sản phẩm gấu bông
    san_pham = db.relationship('SanPhamGauBong', backref='danh_muc', lazy=True)


class SanPhamGauBong(db.Model):
    __tablename__ = 'san_pham_gau_bong'
    __table_args__ = {'extend_existing': True}
    
    id = db.Column(db.Integer, primary_key=True)
    danh_muc_id = db.Column(db.Integer, db.ForeignKey('danh_muc.id'), nullable=False)
    ten_san_pham = db.Column(db.String(200), nullable=False)
    mo_ta_chi_tiet = db.Column(db.Text)
    gia_co_ban = db.Column(db.Numeric(10, 2), nullable=False)
    hinh_anh_chinh = db.Column(db.String(255))
    ngay_tao = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Mối quan hệ 1-nhiều với biến thể sản phẩm và đánh giá
    bien_the = db.relationship('BienTheSanPham', backref='san_pham', lazy=True, cascade='all, delete-orphan')
    danh_gia = db.relationship('DanhGiaSanPham', backref='san_pham', lazy=True, cascade='all, delete-orphan')


class BienTheSanPham(db.Model):
    __tablename__ = 'bien_the_san_pham'
    __table_args__ = {'extend_existing': True}
    
    id = db.Column(db.Integer, primary_key=True)
    san_pham_id = db.Column(db.Integer, db.ForeignKey('san_pham_gau_bong.id'), nullable=False)
    ma_sku = db.Column(db.String(100), unique=True, nullable=False)
    kich_thuoc = db.Column(db.String(50))  # Ví dụ: Size S, M, L, 1m2...
    mau_sac = db.Column(db.String(50))     # Ví dụ: Hồng, Nâu, Trắng...
    gia_ban = db.Column(db.Numeric(10, 2), nullable=False)
    so_luong_ton_kho = db.Column(db.Integer, default=0, nullable=False)


class DanhGiaSanPham(db.Model):
    __tablename__ = 'danh_gia_san_pham'
    __table_args__ = {'extend_existing': True}
    
    id = db.Column(db.Integer, primary_key=True)
    san_pham_id = db.Column(db.Integer, db.ForeignKey('san_pham_gau_bong.id'), nullable=False)
    nguoi_dung_id = db.Column(db.Integer, db.ForeignKey('nguoi_dung.id'), nullable=False)
    don_hang_id = db.Column(db.Integer, db.ForeignKey('don_hang.id'), nullable=True) # Liên kết đơn hàng nếu có
    so_sao = db.Column(db.Integer, nullable=False, default=5)                        # Từ 1 đến 5 sao
    noi_dung = db.Column(db.Text)
    ngay_danh_gia = db.Column(db.DateTime, default=datetime.utcnow)

    # Mối quan hệ tới các bảng liên quan (sử dụng chuỗi để tránh lỗi vòng lặp/lazy load)
    nguoi_dung = db.relationship('NguoiDung', backref=db.backref('danh_gia_san_pham_items', lazy=True))
    don_hang = db.relationship('DonHang', backref=db.backref('danh_gia_san_pham_items', lazy=True))