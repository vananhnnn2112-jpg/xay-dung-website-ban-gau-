from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from datetime import datetime
from co_so_du_lieu.ket_noi_database import db
from mo_hinh.don_hang import DonHang
from functools import wraps

# Khởi tạo Blueprint cho phân hệ thống kê và báo cáo
bp_bao_cao = Blueprint('bao_cao', __name__, url_prefix='/bao-cao')


def admin_required(f):
    """Decorator chỉ cho phép Quản trị viên (Admin) truy cập xem báo cáo doanh thu tài chính"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Vui lòng đăng nhập để tiếp tục!', 'warning')
            return redirect(url_for('tai_khoan.dang_nhap'))
            
        # Chỉ cho phép Admin, nếu là Nhân viên sẽ bị chặn và thông báo lỗi
        if session.get('vai_tro') != 'Admin':
            flash('Bạn không có quyền truy cập vào báo cáo doanh thu (Chỉ dành cho Admin)!', 'danger')
            return redirect(url_for('quan_tri.bang_dieu_khiem'))
            
        return f(*args, **kwargs)
    return decorated_function


@bp_bao_cao.route('/doanh-thu', methods=['GET'])
@admin_required
def thong_ke_doanh_thu():
    """Thống kê tổng hợp doanh thu, lợi nhuận và số lượng đơn hàng theo ngày tính trực tiếp từ đơn hàng hoàn thành"""
    ngay_bat_dau = request.args.get('ngay_bat_dau')
    ngay_ket_thuc = request.args.get('ngay_ket_thuc')
    
    # Truy vấn các đơn hàng có trạng thái 'Hoàn thành'
    query = DonHang.query.filter_by(trang_thai_don_hang='Hoàn thành')
    
    if ngay_bat_dau:
        try:
            query = query.filter(DonHang.ngay_tao >= datetime.strptime(ngay_bat_dau, '%Y-%m-%d'))
        except ValueError:
            pass
            
    if ngay_ket_thuc:
        try:
            # Cộng thêm hết ngày kết thúc (23:59:59) để lấy trọn vẹn dữ liệu trong ngày đó
            query = query.filter(DonHang.ngay_tao <= datetime.strptime(ngay_ket_thuc + ' 23:59:59', '%Y-%m-%d %H:%M:%S'))
        except ValueError:
            pass
        
    # Lấy danh sách đơn hàng đã hoàn thành sau khi lọc, sắp xếp mới nhất lên đầu
    danh_sach_don_thanh_cong = query.order_by(DonHang.ngay_tao.desc()).all()
    
    # Tính toán tổng hợp số liệu tài chính toàn hệ thống
    tong_so_don = len(danh_sach_don_thanh_cong)
    tong_doanh_thu = sum(float(dh.tong_tien or 0) for dh in danh_sach_don_thanh_cong)
    
    # Giả định lợi nhuận ước tính bằng khoảng 40% doanh thu bán hàng
    loi_nhuan_uoc_tinh = tong_doanh_thu * 0.40
    
    # Tự động gom nhóm dữ liệu theo từng ngày để hiển thị lên biểu đồ thống kê
    thong_ke_theo_ngay_dict = {}
    for dh in danh_sach_don_thanh_cong:
        if dh.ngay_tao:
            ngay_str = dh.ngay_tao.strftime('%Y-%m-%d')
            if ngay_str not in thong_ke_theo_ngay_dict:
                thong_ke_theo_ngay_dict[ngay_str] = {
                    'ngay': dh.ngay_tao,
                    'doanh_thu': 0.0,
                    'loi_nhuan': 0.0,
                    'so_don': 0
                }
            tien_don = float(dh.tong_tien or 0)
            thong_ke_theo_ngay_dict[ngay_str]['doanh_thu'] += tien_don
            thong_ke_theo_ngay_dict[ngay_str]['loi_nhuan'] += tien_don * 0.40
            thong_ke_theo_ngay_dict[ngay_str]['so_don'] += 1

    # Chuyển đổi thành danh sách và sắp xếp theo ngày tăng dần để vẽ biểu đồ chính xác
    danh_sach_thong_ke_ngay = sorted(thong_ke_theo_ngay_dict.values(), key=lambda x: x['ngay'])
    
    return render_template(
        'quan_tri/thong_ke_doanh_thu.html',
        tong_so_don=tong_so_don,
        tong_doanh_thu=tong_doanh_thu,
        loi_nhuan_uoc_tinh=loi_nhuan_uoc_tinh,
        danh_sach_don_thanh_cong=danh_sach_don_thanh_cong,
        danh_sach_thong_ke_ngay=danh_sach_thong_ke_ngay,
        ngay_bat_dau=ngay_bat_dau,
        ngay_ket_thuc=ngay_ket_thuc
    )