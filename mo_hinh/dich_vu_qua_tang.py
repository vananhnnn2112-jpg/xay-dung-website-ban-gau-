from co_so_du_lieu.ket_noi_database import db

class DichVuQuaTang(db.Model):
    __tablename__ = 'dich_vu_qua_tang'
    
    # Cho phép ghi đè/cập nhật bảng nếu đã được định nghĩa ở nơi khác
    __table_args__ = {'extend_existing': True}

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ma_dich_vu = db.Column(db.String(50), nullable=False)
    ten_dich_vu = db.Column(db.String(255), nullable=False)
    gia_dich_vu = db.Column(db.Float, nullable=False, default=0.0)
    mo_ta = db.Column(db.Text, nullable=True)
    trang_thai = db.Column(db.Integer, default=1)
    
    # Cột quản lý tồn kho cho dịch vụ quà tặng
    so_luong_ton_kho = db.Column(db.Integer, default=0, nullable=False)

    def __repr__(self):
        return f'<DichVuQuaTang id={self.id} ten={self.ten_dich_vu}>'


class LichSuKhoDichVu(db.Model):
    """Lịch sử nhập/xuất kho cho các dịch vụ quà tặng"""
    __tablename__ = 'lich_su_kho_dich_vu'
    __table_args__ = {'extend_existing': True}
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    dich_vu_id = db.Column(db.Integer, db.ForeignKey('dich_vu_qua_tang.id'), nullable=False)
    loai_giao_dich = db.Column(db.String(50), nullable=False) # 'Nhập kho thêm' hoặc 'Xuất kho'
    so_luong = db.Column(db.Integer, nullable=False)          # Số lượng thay đổi (+ hoặc -)
    ton_sau_cung = db.Column(db.Integer, nullable=False)     # Tồn kho sau giao dịch
    thoi_gian = db.Column(db.DateTime, default=db.func.current_timestamp())
    ghi_chu = db.Column(db.Text, nullable=True)

    dich_vu = db.relationship('DichVuQuaTang', backref=db.backref('lich_su_kho', lazy=True))


class KhuyenMai(db.Model):
    """Quản lý mã giảm giá và chương trình khuyến mại khớp với bảng khuyen_mai trong database"""
    __tablename__ = 'khuyen_mai'
    __table_args__ = {'extend_existing': True}

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ma_code = db.Column(db.String(50), unique=True, nullable=False)          # Mã code để khách nhập (VD: GAUCON10)
    ten_chuong_trinh = db.Column(db.String(255), nullable=True)            # Tên chương trình khuyến mại
    phan_tram_giam = db.Column(db.Float, nullable=True, default=0.0)         # Giảm theo % (VD: 10.0 cho 10%)
    so_tien_giam = db.Column(db.Float, nullable=True, default=0.0)           # Hoặc giảm số tiền trực tiếp (VD: 50000)
    ngay_bat_dau = db.Column(db.DateTime, nullable=True)                     # Thời gian bắt đầu hiệu lực
    ngay_ket_thuc = db.Column(db.DateTime, nullable=True)                    # Khớp đúng tên cột trong CSDL MySQL
    trang_thai = db.Column(db.Integer, default=1)                            # 1: Hoạt động, 0: Khóa/Hết hạn

    def __repr__(self):
        return f'<KhuyenMai id={self.id} code={self.ma_code}>'