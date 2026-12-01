from flask import Flask, render_template, session, send_from_directory
import os
from cau_hinh import config
from co_so_du_lieu.ket_noi_database import db
from mo_hinh.don_hang import GioHang
from mo_hinh.san_pham import SanPhamGauBong, BienTheSanPham, DanhGiaSanPham
from mo_hinh.dich_vu_qua_tang import KhuyenMai  # Import model khuyến mại từ CSDL
from datetime import datetime

# Import các Blueprint phân hệ điều khiển (Controllers)
from dieu_khien.xu_ly_tai_khoan import bp_tai_khoan
from dieu_khien.xu_ly_san_pham import bp_san_pham
from dieu_khien.xu_ly_gio_hang import bp_gio_hang
from dieu_khien.xu_ly_don_hang import bp_quan_ly_dh
from dieu_khien.xu_ly_kho_hang import bp_kho_hang
from dieu_khien.xu_ly_quan_tri import bp_quan_tri
from dieu_khien.xu_ly_bao_cao import bp_bao_cao

# Khởi tạo ứng dụng Flask (chỉ định rõ template_folder='giao_dien')
app = Flask(__name__, template_folder='giao_dien')

# Load cấu hình từ file cau_hinh.py
app.config.from_object(config['development'])

# Khởi tạo DB với ứng dụng Flask
db.init_app(app)

# Tự động truyền biến tổng số lượng giỏ hàng ra toàn bộ các template (Navbar)
@app.context_processor
def inject_cart_count():
    tong_so_luong_gio_hang = 0
    if 'user_id' in session:
        user_id = session.get('user_id')
        try:
            items = GioHang.query.filter_by(nguoi_dung_id=user_id).all()
            tong_so_luong_gio_hang = sum(item.so_luong for item in items)
        except Exception:
            tong_so_luong_gio_hang = 0
    return dict(tong_so_luong_gio_hang=tong_so_luong_gio_hang)

# Đăng ký các Blueprint vào ứng dụng chính
app.register_blueprint(bp_tai_khoan)
app.register_blueprint(bp_san_pham)
app.register_blueprint(bp_gio_hang)
app.register_blueprint(bp_quan_ly_dh)
app.register_blueprint(bp_kho_hang)
app.register_blueprint(bp_quan_tri)
app.register_blueprint(bp_bao_cao)


@app.route('/')
def trang_chu():
    """Route trang chủ của website bán gấu bông - Hiển thị danh sách voucher từ DB"""
    hien_tai = datetime.now()
    
    # Lấy danh sách mã giảm giá đang hoạt động (trang_thai = 1) từ bảng khuyen_mai trong database
    try:
        danh_sach_voucher = KhuyenMai.query.filter(
            KhuyenMai.trang_thai == 1,
            KhuyenMai.ngay_ket_thuc >= hien_tai
        ).all()
    except Exception as e:
        print(f"Lỗi truy vấn voucher: {e}")
        danh_sach_voucher = []

    return render_template('khach_hang/trang_chu.html', danh_sach_voucher=danh_sach_voucher)


# =========================================================================
# ĐOẠN ĐỊNH TUYẾN CHUẨN XÁC ĐỂ PHỤC VỤ ẢNH TỪ THƯ MỤC tinh_chinh/hinh_anh Ở GỐC
# =========================================================================
@app.route('/tinh_chinh/hinh_anh/<path:filename>')
def phuc_vu_anh_goc(filename):
    thu_muc_anh = os.path.join(app.root_path, 'tinh_chinh', 'hinh_anh')
    return send_from_directory(thu_muc_anh, filename)
# =========================================================================


if __name__ == '__main__':
    with app.app_context():
        try:
            db.engine.connect()
            print("=> KẾT NỐI CƠ SỞ DỮ LIỆU MYSQL (XAMPP) THÀNH CÔNG!")
        except Exception as e:
            print(f"=> LỖI KẾT NỐI CSDL: {e}")

    app.run(debug=True, port=5000)