from co_so_du_lieu.ket_noi_database import db
from datetime import datetime

class GioHang(db.Model):
    __tablename__ = 'gio_hang'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nguoi_dung_id = db.Column(db.Integer, db.ForeignKey('nguoi_dung.id'), nullable=False)
    bien_the_san_pham_id = db.Column(db.Integer, db.ForeignKey('bien_the_san_pham.id'), nullable=False, name='Bien_the_san_pham_id')
    so_luong = db.Column(db.Integer, default=1, nullable=False)
    ngay_them = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Bổ sung khai báo cột ghi_chu để SQLAlchemy nhận diện từ database
    ghi_chu = db.Column(db.Text, nullable=True)

    # Thiết lập mối quan hệ (relationships)
    nguoi_dung = db.relationship('NguoiDung', backref=db.backref('gio_hang_items', lazy=True))
    bien_the_san_pham = db.relationship('BienTheSanPham', backref=db.backref('trong_gio_hang', lazy=True))

    def __repr__(self):
        return f'<GioHang id={self.id} user={self.nguoi_dung_id} variant={self.bien_the_san_pham_id}>'