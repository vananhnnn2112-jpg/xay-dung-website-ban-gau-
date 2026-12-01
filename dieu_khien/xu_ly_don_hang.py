from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from co_so_du_lieu.ket_noi_database import db
from mo_hinh.don_hang import DonHang, ChiTietDonHang, GioHang
from mo_hinh.san_pham import BienTheSanPham, DanhGiaSanPham
from mo_hinh.dich_vu_qua_tang import DichVuQuaTang, LichSuKhoDichVu, KhuyenMai
from decimal import Decimal
from datetime import datetime, timedelta, timezone
import random
import string

# Định nghĩa múi giờ Việt Nam (UTC+7)
VIETNAM_TZ = timezone(timedelta(hours=7))

# Khởi tạo Blueprint với đúng tên 'quan_ly_dh' để khớp với các file HTML
bp_quan_ly_dh = Blueprint('quan_ly_dh', __name__, url_prefix='/don-hang')

def tao_ma_don_hang():
    """Hàm phụ trợ tạo mã đơn hàng ngẫu nhiên độc nhất"""
    ky_tu = string.ascii_uppercase + string.digits
    return 'DH-' + ''.join(random.choices(ky_tu, k=6))


@bp_quan_ly_dh.route('/thanh-toan', methods=['GET', 'POST'])
def thanh_toan():
    """Trang thanh toán đơn hàng, hỗ trợ áp dụng/thay đổi mã giảm giá linh hoạt và lưu đơn hàng"""
    if 'user_id' not in session:
        flash('Vui lòng đăng nhập để tiến hành thanh toán!', 'warning')
        return redirect(url_for('tai_khoan.dang_nhap'))
        
    user_id = session['user_id']
    danh_sach_gio_hang = GioHang.query.filter_by(nguoi_dung_id=user_id).all()
    
    if not danh_sach_gio_hang:
        flash('Giỏ hàng của bạn đang trống, không thể thanh toán!', 'warning')
        return redirect(url_for('gio_hang.xem_gio_hang'))
        
    # Xử lý khi khách hàng NHẬP hoặc THAY ĐỔI mã giảm giá ngay tại trang thanh toán
    if request.method == 'POST' and 'ma_giam_gia' in request.form:
        ma_nhap = request.form.get('ma_giam_gia', '').strip().upper()
        if ma_nhap:
            voucher = KhuyenMai.query.filter_by(ma_code=ma_nhap, trang_thai=1).first()
            if voucher:
                session['ma_voucher'] = voucher.ma_code
                session['phan_tram_giam'] = voucher.phan_tram_giam or 0.0
                session['so_tien_giam_tru'] = voucher.so_tien_giam or 0.0
                flash(f'Áp dụng mã giảm giá [{ma_nhap}] thành công! 🎉', 'success')
            else:
                flash('Mã giảm giá không tồn tại hoặc đã hết hạn từ hệ thống quản trị!', 'danger')
        else:
            # Xóa mã giảm giá khỏi session nếu khách xóa trắng ô nhập
            session.pop('ma_voucher', None)
            session.pop('phan_tram_giam', None)
            session.pop('so_tien_giam_tru', None)
            flash('Đã xóa mã giảm giá khỏi đơn hàng.', 'info')
        return redirect(url_for('quan_ly_dh.thanh_toan'))

    # Tính tổng tiền sản phẩm & dịch vụ sử dụng Decimal
    tong_tien = Decimal('0')
    for item in danh_sach_gio_hang:
        gia_sp = Decimal(str(item.bien_the.gia_ban)) if (item.bien_the and item.bien_the.gia_ban is not None) else Decimal('0')
        
        gia_dv = Decimal('0')
        if hasattr(item, 'dich_vu') and item.dich_vu and getattr(item.dich_vu, 'gia_dich_vu', None) is not None:
            gia_dv = Decimal(str(item.dich_vu.gia_dich_vu))
        elif hasattr(item, 'dich_vu_id') and item.dich_vu_id:
            dv = DichVuQuaTang.query.get(item.dich_vu_id)
            if dv and dv.gia_dich_vu is not None:
                gia_dv = Decimal(str(dv.gia_dich_vu))
                
        tong_tien += (gia_sp + gia_dv) * Decimal(str(item.so_luong))
    
    # Tính toán giảm giá từ session nếu có
    giam_gia = Decimal('0')
    if 'phan_tram_giam' in session and session['phan_tram_giam'] > 0:
        giam_gia = tong_tien * (Decimal(str(session['phan_tram_giam'])) / Decimal('100'))
    elif 'so_tien_giam_tru' in session and session['so_tien_giam_tru'] > 0:
        giam_gia = Decimal(str(session['so_tien_giam_tru']))
        
    tong_thanh_toan = max(Decimal('0'), tong_tien - giam_gia)

    # Xử lý khi khách hàng ấn nút "XÁC NHẬN ĐẶT HÀNG NGAY"
    if request.method == 'POST' and 'ten_nguoi_nhan' in request.form:
        ten_nguoi_nhan = request.form.get('ten_nguoi_nhan')
        so_dien_thoai_nhan = request.form.get('so_dien_thoai_nhan')
        dia_chi_giao_hang = request.form.get('dia_chi_giao_hang')
        ten_nguoi_gui = request.form.get('loi_nhan_thiep', '') # Lời nhắn thiệp / người gửi
        phuong_thuc_thanh_toan = request.form.get('phuong_thuc_thanh_toan', 'COD')
        
        # Tạo mã đơn hàng mới độc nhất
        ma_dh = tao_ma_don_hang()
        while DonHang.query.filter_by(ma_don_hang=ma_dh).first():
            ma_dh = tao_ma_don_hang()
            
        try:
            # 1. Tạo bản ghi đơn hàng mới
            don_hang_moi = DonHang(
                ma_don_hang=ma_dh,
                nguoi_dung_id=user_id,
                ten_nguoi_nhan=ten_nguoi_nhan,
                so_dien_thoai_nhan=so_dien_thoai_nhan,
                dia_chi_giao_hang=dia_chi_giao_hang,
                ten_nguoi_gui=ten_nguoi_gui,
                tong_tien=tong_thanh_toan,
                giam_gia=giam_gia,
                ma_voucher_su_dung=session.get('ma_voucher', None),
                phuong_thuc_thanh_toan=phuong_thuc_thanh_toan,
                trang_thai_thanh_toan='Đã thanh toán' if phuong_thuc_thanh_toan != 'COD' else 'Chưa thanh toán',
                trang_thai_don_hang='Chờ xác nhận',
                ngay_tao=datetime.now(VIETNAM_TZ)
            )
            db.session.add(don_hang_moi)
            db.session.flush() # Lấy ID đơn hàng mới tạo
            
            # 2. Thêm chi tiết đơn hàng, trừ tồn kho sản phẩm và dịch vụ
            for item in danh_sach_gio_hang:
                gia_sp = Decimal(str(item.bien_the.gia_ban)) if (item.bien_the and item.bien_the.gia_ban is not None) else Decimal('0')
                
                gia_dv = Decimal('0')
                if hasattr(item, 'dich_vu') and item.dich_vu and getattr(item.dich_vu, 'gia_dich_vu', None) is not None:
                    gia_dv = Decimal(str(item.dich_vu.gia_dich_vu))
                elif hasattr(item, 'dich_vu_id') and item.dich_vu_id:
                    dv = DichVuQuaTang.query.get(item.dich_vu_id)
                    if dv and dv.gia_dich_vu is not None:
                        gia_dv = Decimal(str(dv.gia_dich_vu))
                        
                don_gia_tong = gia_sp + gia_dv
                
                chi_tiet = ChiTietDonHang(
                    don_hang_id=don_hang_moi.id,
                    bien_the_san_pham_id=item.bien_the_san_pham_id,
                    dich_vu_id=item.dich_vu_id if hasattr(item, 'dich_vu_id') else None,
                    so_luong=item.so_luong,
                    don_gia=don_gia_tong
                )
                db.session.add(chi_tiet)
                
                # Trừ số lượng tồn kho biến thể sản phẩm
                bien_the = BienTheSanPham.query.get(item.bien_the_san_pham_id)
                if bien_the:
                    bien_the.so_luong_ton_kho -= item.so_luong
                
                # Trừ tồn kho dịch vụ quà tặng nếu có chọn
                dich_vu_id_val = getattr(item, 'dich_vu_id', None)
                if dich_vu_id_val:
                    dv_obj = DichVuQuaTang.query.get(dich_vu_id_val)
                    if dv_obj and hasattr(dv_obj, 'so_luong_ton_kho'):
                        dv_obj.so_luong_ton_kho -= item.so_luong
                        ls_kho = LichSuKhoDichVu(
                            dich_vu_id=dv_obj.id,
                            loai_giao_dich='Xuất kho (Đơn hàng)',
                            so_luong=-item.so_luong,
                            ton_sau_cung=dv_obj.so_luong_ton_kho,
                            ghi_chu=f'Tự động trừ khi khách đặt đơn hàng {ma_dh}'
                        )
                        db.session.add(ls_kho)
                    
                # Xóa sản phẩm khỏi giỏ hàng
                db.session.delete(item)
                
            # 3. CHỈ KHI BẤM ĐẶT HÀNG: Cập nhật trạng thái mã giảm giá thành 0 (vô hiệu hóa sau khi sử dụng)
            ma_v_dung = session.get('ma_voucher')
            if ma_v_dung:
                voucher_db = KhuyenMai.query.filter_by(ma_code=ma_v_dung).first()
                if voucher_db:
                    voucher_db.trang_thai = 0

            # 4. Xóa session voucher sau khi đặt thành công
            session.pop('ma_voucher', None)
            session.pop('phan_tram_giam', None)
            session.pop('so_tien_giam_tru', None)

            db.session.commit()
            flash(f'Đặt hàng thành công! Mã đơn hàng của bạn là: {ma_dh}', 'success')
            return redirect(url_for('quan_ly_dh.lich_su_don_hang'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Có lỗi xảy ra khi đặt hàng: {str(e)}', 'danger')
            return redirect(url_for('quan_ly_dh.thanh_toan'))
        
    return render_template(
        'khach_hang/thanh_toan.html', 
        danh_sach_gio_hang=danh_sach_gio_hang, 
        tong_tien=tong_tien,
        giam_gia=giam_gia,
        tong_thanh_toan=tong_thanh_toan
    )


@bp_quan_ly_dh.route('/danh-gia/<int:don_hang_id>/<int:san_pham_id>', methods=['POST'])
def gui_danh_gia(don_hang_id, san_pham_id):
    """Xử lý gửi đánh giá sản phẩm khi đơn hàng đã hoàn thành"""
    if 'user_id' not in session:
        flash('Vui lòng đăng nhập để đánh giá sản phẩm!', 'warning')
        return redirect(url_for('tai_khoan.dang_nhap'))
        
    don_hang = DonHang.query.get_or_404(don_hang_id)
    if don_hang.nguoi_dung_id != session['user_id']:
        flash('Bạn không có quyền đánh giá đơn hàng này!', 'danger')
        return redirect(url_for('quan_ly_dh.lich_su_don_hang'))
        
    if don_hang.trang_thai_don_hang != 'Hoàn thành':
        flash('Chỉ có thể đánh giá sản phẩm khi đơn hàng đã ở trạng thái Hoàn thành!', 'warning')
        return redirect(url_for('quan_ly_dh.chi_tiet_don_hang', don_hang_id=don_hang_id))
        
    so_sao = request.form.get('so_sao', 5, type=int)
    noi_dung = request.form.get('noi_dung', '').strip()
    
    # Kiểm tra xem khách đã đánh giá sản phẩm trong đơn này chưa, nếu có thì cập nhật, chưa thì tạo mới
    danh_gia_cu = DanhGiaSanPham.query.filter_by(don_hang_id=don_hang_id, san_pham_id=san_pham_id, nguoi_dung_id=session['user_id']).first()
    if danh_gia_cu:
        danh_gia_cu.so_sao = so_sao
        danh_gia_cu.noi_dung = noi_dung
        flash('Cập nhật đánh giá thành công!', 'success')
    else:
        danh_gia_moi = DanhGiaSanPham(
            san_pham_id=san_pham_id,
            nguoi_dung_id=session['user_id'],
            don_hang_id=don_hang_id,
            so_sao=so_sao,
            noi_dung=noi_dung
        )
        db.session.add(danh_gia_moi)
        flash('Gửi đánh giá sản phẩm thành công! Cảm ơn bạn ⭐', 'success')
        
    db.session.commit()
    return redirect(url_for('quan_ly_dh.chi_tiet_don_hang', don_hang_id=don_hang_id))


@bp_quan_ly_dh.route('/api/kiem-tra-thanh-toan/<int:don_hang_id>', methods=['GET'])
def kiem_tra_thanh_toan_api(don_hang_id):
    """API kiểm tra trạng thái thanh toán đơn hàng (dùng cho AJAX quét mã QR)"""
    don_hang = DonHang.query.get_or_404(don_hang_id)
    da_thanh_toan = (don_hang.trang_thai_thanh_toan == 'Đã thanh toán')
    return jsonify({
        'success': True,
        'da_thanh_toan': da_thanh_toan,
        'trang_thai': don_hang.trang_thai_thanh_toan
    })


@bp_quan_ly_dh.route('/lich-su', methods=['GET'])
def lich_su_don_hang():
    """Xem lịch sử và theo dõi tình trạng các đơn hàng của khách hàng"""
    if 'user_id' not in session:
        flash('Vui lòng đăng nhập để xem lịch sử đơn hàng!', 'warning')
        return redirect(url_for('tai_khoan.dang_nhap'))
        
    user_id = session['user_id']
    danh_sach_don = DonHang.query.filter_by(nguoi_dung_id=user_id).order_by(DonHang.ngay_tao.desc()).all()
    
    return render_template('khach_hang/lich_su_don_hang.html', danh_sach_don=danh_sach_don)


@bp_quan_ly_dh.route('/chi-tiet/<int:don_hang_id>', methods=['GET'])
def chi_tiet_don_hang(don_hang_id):
    """Xem chi tiết một đơn hàng cụ thể"""
    if 'user_id' not in session:
        return redirect(url_for('tai_khoan.dang_nhap'))
        
    don_hang = DonHang.query.get_or_404(don_hang_id)
    
    if don_hang.nguoi_dung_id != session['user_id'] and session.get('vai_tro') not in ['Admin', 'NhanVien']:
        flash('Bạn không có quyền xem đơn hàng này!', 'danger')
        return redirect(url_for('quan_ly_dh.lich_su_don_hang'))
        
    return render_template('khach_hang/chi_tiet_don_hang.html', don_hang=don_hang)


@bp_quan_ly_dh.route('/quan-ly', methods=['GET'])
def quan_ly_danh_sach_don_hang():
    """Trang quản lý đơn hàng dành cho Admin và Nhân viên"""
    if 'user_id' not in session or session.get('vai_tro') not in ['Admin', 'NhanVien']:
        flash('Vui lòng đăng nhập bằng tài khoản quản trị để truy cập!', 'danger')
        return redirect(url_for('tai_khoan.dang_nhap'))
        
    danh_sach_dh = DonHang.query.order_by(DonHang.ngay_tao.desc()).all()
    return render_template('quan_tri/quan_ly_don_hang.html', danh_sach_dh=danh_sach_dh)


@bp_quan_ly_dh.route('/quan-tri/cap-nhat-trang-thai/<int:don_hang_id>', methods=['POST'])
def cap_nhat_trang_thai_don_hang(don_hang_id):
    """Dành cho Quản trị viên/Nhân viên: Cập nhật trạng thái đơn hàng"""
    if 'user_id' not in session or session.get('vai_tro') not in ['Admin', 'NhanVien']:
        flash('Bạn không có quyền thực hiện thao tác này!', 'danger')
        return redirect(url_for('tai_khoan.dang_nhap'))
        
    don_hang = DonHang.query.get_or_404(don_hang_id)
    trang_thai_moi = request.form.get('trang_thai_don_hang')
    trang_thai_thanh_toan_moi = request.form.get('trang_thai_thanh_toan')
    
    if trang_thai_moi:
        don_hang.trang_thai_don_hang = trang_thai_moi
    if trang_thai_thanh_toan_moi:
        don_hang.trang_thai_thanh_toan = trang_thai_thanh_toan_moi
        
    db.session.commit()
    flash(f'Đã cập nhật trạng thái đơn hàng {don_hang.ma_don_hang} thành công!', 'success')
    return redirect(request.referrer or url_for('quan_ly_dh.quan_ly_danh_sach_don_hang'))