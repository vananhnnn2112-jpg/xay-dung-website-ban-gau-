from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from datetime import datetime
from co_so_du_lieu.ket_noi_database import db
from mo_hinh.nguoi_dung import NguoiDung
from mo_hinh.don_hang import DonHang
from mo_hinh.san_pham import SanPhamGauBong
from mo_hinh.thong_ke import KhuyenMai
from functools import wraps

# Khởi tạo Blueprint cho phân hệ quản trị chung
bp_quan_tri = Blueprint('quan_tri', __name__, url_prefix='/quan-tri')

# Khởi tạo Blueprint riêng cho quản lý đơn hàng (khớp tuyệt đối với template HTML quan_ly_don_hang.html)
bp_quan_ly_dh = Blueprint('quan_ly_dh', __name__, url_prefix='/quan-tri')


def admin_required(f):
    """Decorator chỉ cho phép tài khoản Admin truy cập"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Vui lòng đăng nhập để tiếp tục!', 'warning')
            return redirect(url_for('tai_khoan.dang_nhap'))
        if session.get('vai_tro') != 'Admin':
            flash('Chỉ có tài khoản Admin tối cao mới được phép truy cập chức năng này!', 'danger')
            return redirect(url_for('quan_tri.bang_dieu_khiem'))
        return f(*args, **kwargs)
    return decorated_function


def nhan_vien_hoac_admin_required(f):
    """Decorator cho phép cả Admin và Nhân viên truy cập"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Vui lòng đăng nhập để tiếp tục!', 'warning')
            return redirect(url_for('tai_khoan.dang_nhap'))
        if session.get('vai_tro') not in ['Admin', 'NhanVien']:
            flash('Bạn không có quyền truy cập vào phân hệ quản trị này!', 'danger')
            return redirect(url_for('tai_khoan.dang_nhap'))
        return f(*args, **kwargs)
    return decorated_function


# ==========================================
# 1. BẢNG ĐIỀU KHIỂN (DASHBOARD)
# ==========================================
@bp_quan_tri.route('/dashboard', methods=['GET'])
@nhan_vien_hoac_admin_required
def bang_dieu_khiem():
    """Trang Bảng điều khiển tổng quan (Dashboard) tính toán doanh thu động từ đơn hàng Hoàn thành"""
    tong_khach_hang = NguoiDung.query.filter_by(vai_tro='KhachHang').count()
    tong_san_pham = SanPhamGauBong.query.count()
    tong_don_hang = DonHang.query.count()
    
    # Tính tổng doanh thu trực tiếp từ các đơn hàng đã hoàn thành
    don_hang_thanh_cong = DonHang.query.filter_by(trang_thai_don_hang='Hoàn thành').all()
    tong_doanh_thu = sum(float(dh.tong_tien or 0) for dh in don_hang_thanh_cong)
    
    # Lấy 5 đơn hàng mới nhất
    don_hang_moi = DonHang.query.order_by(DonHang.ngay_tao.desc()).limit(5).all()
    
    san_pham_ton_kho_thap = []
    
    return render_template(
        'quan_tri/bang_dieu_khiem.html',
        tong_khach_hang=tong_khach_hang,
        tong_san_pham=tong_san_pham,
        tong_don_hang=tong_don_hang,
        tong_doanh_thu=tong_doanh_thu,
        don_hang_moi=don_hang_moi,
        san_pham_ton_kho_thap=san_pham_ton_kho_thap
    )


# ==========================================
# 2. QUẢN LÝ KHÁCH HÀNG
# ==========================================
@bp_quan_tri.route('/khach-hang', methods=['GET'])
@nhan_vien_hoac_admin_required
def quan_ly_khach_hang():
    """Quản lý danh sách khách hàng và trạng thái tài khoản (Khóa / Mở khóa)"""
    danh_sach_kh = NguoiDung.query.filter_by(vai_tro='KhachHang').all()
    return render_template('quan_tri/quan_ly_khach_hang.html', danh_sach_kh=danh_sach_kh)


@bp_quan_tri.route('/khach-hang/doi-trang-thai/<int:user_id>', methods=['POST'])
@nhan_vien_hoac_admin_required
def doi_trang_thai_tai_khoan(user_id):
    """Đổi trạng thái tài khoản linh hoạt (Kích hoạt / Khóa)"""
    user = NguoiDung.query.get_or_404(user_id)
    user.trang_thai = not user.trang_thai
    db.session.commit()
    
    trang_thai_str = "kích hoạt" if user.trang_thai else "khóa"
    flash(f'Đã {trang_thai_str} tài khoản {user.ten_dang_nhap} thành công!', 'success')
    
    if request.referrer:
        return redirect(request.referrer)
    return redirect(url_for('quan_tri.quan_ly_khach_hang'))


# ==========================================
# 3. QUẢN LÝ KHUYẾN MÃI
# ==========================================
@bp_quan_tri.route('/khuyen-mai', methods=['GET', 'POST'])
@nhan_vien_hoac_admin_required
def quan_ly_khuyen_mai():
    """Quản lý danh sách chương trình khuyến mãi và tạo mã giảm giá mới"""
    if request.method == 'POST':
        ma_code = request.form.get('ma_code', '').upper().strip()
        ten_chuong_trinh = request.form.get('ten_chuong_trinh', '')
        phan_tram_giam = request.form.get('phan_tram_giam', type=float) or 0.0
        so_tien_giam = request.form.get('so_tien_giam', type=float) or 0.0
        
        ngay_bat_dau_str = request.form.get('ngay_bat_dau')
        ngay_ket_thuc_str = request.form.get('ngay_ket_thuc')
        
        ngay_bat_dau = datetime.strptime(ngay_bat_dau_str, '%Y-%m-%dT%H:%M') if ngay_bat_dau_str else None
        ngay_ket_thuc = datetime.strptime(ngay_ket_thuc_str, '%Y-%m-%dT%H:%M') if ngay_ket_thuc_str else None
        
        km_moi = KhuyenMai(
            ma_code=ma_code,
            ten_chuong_trinh=ten_chuong_trinh,
            phan_tram_giam=phan_tram_giam,
            so_tien_giam=so_tien_giam,
            ngay_bat_dau=ngay_bat_dau,
            ngay_ket_thuc=ngay_ket_thuc,
            trang_thai=True
        )
        db.session.add(km_moi)
        db.session.commit()
        
        flash(f'Tạo mã khuyến mãi {ma_code} thành công!', 'success')
        return redirect(url_for('quan_tri.quan_ly_khuyen_mai'))
        
    danh_sach_km = KhuyenMai.query.all()
    return render_template('quan_tri/quan_ly_khuyen_mai.html', danh_sach_km=danh_sach_km)


@bp_quan_tri.route('/khuyen-mai/doi-trang-thai/<int:km_id>', methods=['POST'])
@nhan_vien_hoac_admin_required
def doi_trang_thai_khuyen_mai(km_id):
    """Đổi trạng thái kích hoạt / ngừng hoạt động của mã khuyến mãi"""
    km = KhuyenMai.query.get_or_404(km_id)
    km.trang_thai = not km.trang_thai
    db.session.commit()
    
    trang_thai_str = "kích hoạt" if km.trang_thai else "ngừng hoạt động"
    flash(f'Đã {trang_thai_str} mã khuyến mãi {km.ma_code} thành công!', 'success')
    
    if request.referrer:
        return redirect(request.referrer)
    return redirect(url_for('quan_tri.quan_ly_khuyen_mai'))


# ==========================================
# 4. QUẢN LÝ NHÂN VIÊN (CHỈ ADMIN)
# ==========================================
@bp_quan_tri.route('/nhan-vien', methods=['GET', 'POST'])
@admin_required
def quan_ly_nhan_vien():
    """Quản lý danh sách nhân viên và phân quyền tài khoản hệ thống (CHỈ DÀNH CHO ADMIN)"""
    danh_sach_nv = NguoiDung.query.filter(NguoiDung.vai_tro != 'KhachHang').all()
    return render_template('quan_tri/quan_ly_nhan_vien.html', danh_sach_nv=danh_sach_nv)


# ==========================================
# 5. QUẢN LÝ ĐƠN HÀNG (Hỗ trợ cả 2 Blueprint để chống lỗi BuildError)
# ==========================================
@bp_quan_tri.route('/don-hang', methods=['GET'])
@bp_quan_ly_dh.route('/don-hang', methods=['GET'])
@nhan_vien_hoac_admin_required
def danh_sach_don_hang():
    """Quản lý danh sách toàn bộ đơn hàng trong hệ thống quản trị"""
    danh_sach_dh = DonHang.query.order_by(DonHang.ngay_tao.desc()).all()
    return render_template('quan_tri/quan_ly_don_hang.html', danh_sach_dh=danh_sach_dh)


# Alias tương thích nếu template gọi quan_ly_don_hang
@bp_quan_tri.route('/quan-ly-don-hang', methods=['GET'])
@nhan_vien_hoac_admin_required
def quan_ly_don_hang():
    return danh_sach_don_hang()


@bp_quan_tri.route('/don-hang/chi-tiet/<int:don_hang_id>', methods=['GET'])
@bp_quan_ly_dh.route('/don-hang/chi-tiet/<int:don_hang_id>', methods=['GET'])
@nhan_vien_hoac_admin_required
def chi_tiet_don_hang(don_hang_id):
    """Trang xem chi tiết đơn hàng, sản phẩm và dịch vụ đi kèm"""
    don_hang = DonHang.query.get_or_404(don_hang_id)
    chi_tiet_san_pham = don_hang.chi_tiet_don_hang if hasattr(don_hang, 'chi_tiet_don_hang') else []
    
    return render_template(
        'quan_tri/chi_tiet_don_hang.html',
        don_hang=don_hang,
        chi_tiet_san_pham=chi_tiet_san_pham
    )


@bp_quan_tri.route('/don-hang/cap-nhat-trang-thai/<int:don_hang_id>', methods=['POST'])
@bp_quan_ly_dh.route('/don-hang/cap-nhat-trang-thai/<int:don_hang_id>', methods=['POST'])
@nhan_vien_hoac_admin_required
def cap_nhat_trang_thai_don_hang(don_hang_id):
    """Cập nhật trạng thái xử lý đơn hàng và tự động đồng bộ doanh thu"""
    don_hang = DonHang.query.get_or_404(don_hang_id)
    trang_thai_moi = request.form.get('trang_thai_don_hang')
    
    if trang_thai_moi:
        don_hang.trang_thai_don_hang = trang_thai_moi
        # Nếu đơn hàng chuyển sang trạng thái Hoàn thành, tự động đánh dấu đã thanh toán
        if trang_thai_moi == 'Hoàn thành':
            don_hang.trang_thai_thanh_toan = 'Đã thanh toán'
            
        db.session.commit()
        flash(f'Đã cập nhật trạng thái đơn hàng {don_hang.ma_don_hang} thành "{trang_thai_moi}" thành công!', 'success')
    else:
        flash('Trạng thái không hợp lệ!', 'danger')
        
    if request.referrer:
        return redirect(request.referrer)
    return redirect(url_for('quan_ly_dh.danh_sach_don_hang'))