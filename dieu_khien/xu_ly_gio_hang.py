from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from co_so_du_lieu.ket_noi_database import db
from mo_hinh.don_hang import GioHang
from mo_hinh.san_pham import BienTheSanPham
from mo_hinh.dich_vu_qua_tang import DichVuQuaTang
from mo_hinh.dich_vu_qua_tang import KhuyenMai  # Import chính xác model KhuyenMai từ file mô hình

# Khởi tạo Blueprint cho phân hệ giỏ hàng
bp_gio_hang = Blueprint('gio_hang', __name__, url_prefix='/gio-hang')

@bp_gio_hang.route('/', methods=['GET', 'POST'])
def xem_gio_hang():
    """Hiển thị danh sách giỏ hàng, dịch vụ đi kèm và xử lý áp dụng mã giảm giá"""
    if 'user_id' not in session:
        flash('Vui lòng đăng nhập để xem giỏ hàng!', 'warning')
        return redirect(url_for('tai_khoan.dang_nhap'))
        
    user_id = session['user_id']
    danh_sach_gio_hang = GioHang.query.filter_by(nguoi_dung_id=user_id).all()
    
    # Xử lý khi khách hàng bấm nút "Áp dụng" mã giảm giá
    if request.method == 'POST':
        ma_nhap = request.form.get('ma_giam_gia', '').strip().upper()
        if ma_nhap:
            # Truy vấn đúng bảng khuyen_mai trong cơ sở dữ liệu
            voucher = KhuyenMai.query.filter_by(ma_code=ma_nhap, trang_thai=1).first()
            if voucher:
                session['ma_voucher'] = voucher.ma_code
                session['phan_tram_giam'] = voucher.phan_tram_giam or 0.0
                session['so_tien_giam_tru'] = voucher.so_tien_giam or 0.0
                flash(f'Áp dụng mã giảm giá [{ma_nhap}] thành công! 🎉', 'success')
            else:
                flash('Mã giảm giá không tồn tại hoặc đã hết hạn!', 'danger')
        return redirect(url_for('gio_hang.xem_gio_hang'))
    
    # Tính tổng tiền tạm tính (ép kiểu float an toàn để tránh lỗi Decimal + float)
    tong_tien = 0.0
    for item in danh_sach_gio_hang:
        gia_sp = float(item.bien_the.gia_ban) if (item.bien_the and item.bien_the.gia_ban) else 0.0
        # Kiểm tra an toàn đối với dịch vụ đi kèm của giỏ hàng
        gia_dv = float(item.dich_vu.gia_dich_vu) if (item.dich_vu is not None and item.dich_vu.gia_dich_vu) else 0.0
        tong_tien += (gia_sp + gia_dv) * item.so_luong
    
    # Tính toán giảm giá từ session nếu có
    giam_gia = 0.0
    if 'phan_tram_giam' in session and session['phan_tram_giam'] > 0:
        giam_gia = tong_tien * (session['phan_tram_giam'] / 100.0)
    elif 'so_tien_giam_tru' in session and session['so_tien_giam_tru'] > 0:
        giam_gia = session['so_tien_giam_tru']
        
    tong_thanh_toan = max(0.0, tong_tien - giam_gia)
    
    return render_template(
        'khach_hang/gio_hang.html',
        danh_sach_gio_hang=danh_sach_gio_hang,
        tong_tien=tong_tien,
        giam_gia=giam_gia,
        tong_thanh_toan=tong_thanh_toan
    )


@bp_gio_hang.route('/them/<int:bien_the_id>', methods=['POST'])
def them_vao_gio_hang(bien_the_id):
    """Thêm sản phẩm kèm dịch vụ quà tặng vào giỏ hàng và điều hướng theo nút bấm"""
    if 'user_id' not in session:
        flash('Vui lòng đăng nhập để thêm sản phẩm vào giỏ hàng!', 'warning')
        return redirect(url_for('tai_khoan.dang_nhap'))
        
    user_id = session['user_id']
    
    # Lấy thông tin từ form chi tiết sản phẩm
    bt_id = request.form.get('bien_the_id', type=int) or bien_the_id
    so_luong = request.form.get('so_luong', 1, type=int)
    dich_vu_id = request.form.get('dich_vu_id', type=int)  # Lấy ID dịch vụ quà tặng khách chọn
    if not dich_vu_id:
        dich_vu_id = None  # Nếu không chọn hoặc chọn rỗng thì gán là None
        
    hanh_dong = request.form.get('hanh_dong', 'them_gio')
    
    # Kiểm tra biến thể sản phẩm có tồn tại không
    bien_the = BienTheSanPham.query.get_or_404(bt_id)
    
    if bien_the.so_luong_ton_kho < so_luong:
        flash(f'Số lượng trong kho không đủ! Chỉ còn lại {bien_the.so_luong_ton_kho} sản phẩm.', 'danger')
        return redirect(url_for('san_pham.chi_tiet_san_pham', san_pham_id=bien_the.san_pham_id))
        
    # Kiểm tra xem sản phẩm cùng biến thể VÀ cùng dịch vụ đã có trong giỏ hàng chưa
    item_gio_hang = GioHang.query.filter_by(
        nguoi_dung_id=user_id, 
        bien_the_san_pham_id=bt_id,
        dich_vu_id=dich_vu_id
    ).first()
    
    if item_gio_hang:
        # Nếu trùng sản phẩm, biến thể và dịch vụ thì cộng dồn số lượng
        item_gio_hang.so_luong += so_luong
    else:
        # Nếu chưa có thì khởi tạo bản ghi mới trong giỏ hàng kèm dịch vụ
        item_gio_hang = GioHang(
            nguoi_dung_id=user_id,
            bien_the_san_pham_id=bt_id,
            dich_vu_id=dich_vu_id,
            so_luong=so_luong
        )
        db.session.add(item_gio_hang)
        
    db.session.commit()
    
    # ĐIỀU HƯỚNG DỰA TRÊN NÚT BẤM CỦA KHÁCH HÀNG
    if hanh_dong == 'mua_ngay':
        return redirect(url_for('quan_ly_dh.thanh_toan'))
        
    flash('Đã thêm sản phẩm kèm dịch vụ vào giỏ hàng thành công!', 'success')
    return redirect(url_for('gio_hang.xem_gio_hang'))


@bp_gio_hang.route('/cap-nhat/<int:item_id>', methods=['POST'])
def cap_nhat_gio_hang(item_id):
    """Cập nhật số lượng sản phẩm trong giỏ hàng"""
    if 'user_id' not in session:
        return redirect(url_for('tai_khoan.dang_nhap'))
        
    item = GioHang.query.get_or_404(item_id)
    so_luong_moi = request.form.get('so_luong', type=int)
    
    if so_luong_moi and so_luong_moi > 0:
        if item.bien_the and item.bien_the.so_luong_ton_kho < so_luong_moi:
            flash(f'Số lượng trong kho không đủ (Kho chỉ còn {item.bien_the.so_luong_ton_kho}).', 'danger')
        else:
            item.so_luong = so_luong_moi
            db.session.commit()
            flash('Đã cập nhật giỏ hàng!', 'success')
            
    return redirect(url_for('gio_hang.xem_gio_hang'))


@bp_gio_hang.route('/xoa/<int:item_id>', methods=['POST'])
def xoa_khoi_gio_hang(item_id):
    """Xóa một sản phẩm khỏi giỏ hàng"""
    if 'user_id' not in session:
        return redirect(url_for('tai_khoan.dang_nhap'))
        
    item = GioHang.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    
    flash('Đã xóa sản phẩm khỏi giỏ hàng.', 'info')
    return redirect(url_for('gio_hang.xem_gio_hang'))