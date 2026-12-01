from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from co_so_du_lieu.ket_noi_database import db
from mo_hinh.san_pham import SanPhamGauBong, BienTheSanPham
from mo_hinh.thong_ke import LichSuKho, CanHaoTonKho
from functools import wraps

# Khởi tạo Blueprint cho phân hệ kho hàng
bp_kho_hang = Blueprint('kho_hang', __name__, url_prefix='/kho-hang')


def kho_hang_required(f):
    """Decorator kiểm tra quyền Quản trị hoặc Nhân viên kho (Cả Admin & NhanVien đều được phép)"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('vai_tro') not in ['Admin', 'NhanVien']:
            flash('Bạn không có quyền truy cập vào quản lý kho hàng!', 'danger')
            return redirect(url_for('tai_khoan.dang_nhap'))
        return f(*args, **kwargs)
    return decorated_function


@bp_kho_hang.route('/ton-kho', methods=['GET'])
@kho_hang_required
def quan_ly_ton_kho():
    """Xem danh sách tồn kho của tất cả các biến thể sản phẩm gấu bông"""
    danh_sach_bien_the = BienTheSanPham.query.all()
    danh_sach_canh_bao = CanHaoTonKho.query.filter_by(trang_thai_canh_bao='Chưa xử lý').all()
    
    return render_template(
        'quan_tri/quan_ly_ton_kho.html',
        danh_sach_bien_the=danh_sach_bien_the,
        danh_sach_canh_bao=danh_sach_canh_bao
    )


@bp_kho_hang.route('/them', methods=['GET'])
@kho_hang_required
def giao_dien_them_kho():
    """Hiển thị trang form thêm biến thể và dịch vụ đi kèm vào kho"""
    danh_sach_san_pham = SanPhamGauBong.query.all()
    return render_template('quan_tri/them_kho_hang.html', danh_sach_san_pham=danh_sach_san_pham)


@bp_kho_hang.route('/xu-ly-them', methods=['POST'])
@kho_hang_required
def xu_ly_them_kho():
    """Nhận dữ liệu từ form thêm kho (Phân theo biến thể size, màu và dịch vụ kèm theo)"""
    san_pham_id = request.form.get('san_pham_id', type=int)
    kich_thuoc = request.form.get('kich_thuoc', '').strip()
    mau_sac = request.form.get('mau_sac', '').strip()
    gia_ban = request.form.get('gia_ban', type=float)
    so_luong_ton_kho = request.form.get('so_luong_ton_kho', type=int)
    
    # Lấy danh sách vật dụng / dịch vụ đi kèm được tích chọn từ form
    danh_sach_dich_vu = request.form.getlist('dich_vu')
    dich_vu_str = ", ".join(danh_sach_dich_vu) if danh_sach_dich_vu else ""

    if not san_pham_id or not kich_thuoc or not mau_sac or gia_ban is None or so_luong_ton_kho is None:
        flash('Vui lòng điền đầy đủ thông tin bắt buộc!', 'danger')
        return redirect(url_for('kho_hang.giao_dien_them_kho'))

    # Kiểm tra xem biến thể (size + màu) của sản phẩm này đã tồn tại chưa
    bien_the_cu = BienTheSanPham.query.filter_by(
        san_pham_id=san_pham_id,
        kich_thuoc=kich_thuoc,
        mau_sac=mau_sac
    ).first()

    if bien_the_cu:
        # Nếu đã có thì cộng dồn số lượng tồn kho và cập nhật giá mới
        bien_the_cu.so_luong_ton_kho += so_luong_ton_kho
        bien_the_cu.gia_ban = gia_ban
        
        # Lưu lịch sử kho cho việc nhập thêm
        lich_su = LichSuKho(
            bien_the_san_pham_id=bien_the_cu.id,
            loai_giao_dich='Nhập kho',
            so_luong_thay_doi=so_luong_ton_kho,
            so_luong_ton_sau_cung=bien_the_cu.so_luong_ton_kho,
            ghi_chu=f"Nhập thêm biến thể (Size: {kich_thuoc}, Màu: {mau_sac}). Dịch vụ kèm: {dich_vu_str}",
            nhan_vien_id=session.get('user_id')
        )
        db.session.add(lich_su)
        flash(f'Biến thể (Size: {kich_thuoc} - Màu: {mau_sac}) đã tồn tại. Đã cộng dồn số lượng thành công!', 'success')
    else:
        # Nếu chưa có thì tạo mới biến thể kho
        bien_the_moi = BienTheSanPham(
            san_pham_id=san_pham_id,
            kich_thuoc=kich_thuoc,
            mau_sac=mau_sac,
            gia_ban=gia_ban,
            so_luong_ton_kho=so_luong_ton_kho
        )
        db.session.add(bien_the_moi)
        db.session.flush()  # Lấy ID biến thể mới tạo để ghi lịch sử kho
        
        # Lưu lịch sử kho
        lich_su = LichSuKho(
            bien_the_san_pham_id=bien_the_moi.id,
            loai_giao_dich='Nhập kho',
            so_luong_thay_doi=so_luong_ton_kho,
            so_luong_ton_sau_cung=bien_the_moi.so_luong_ton_kho,
            ghi_chu=f"Tạo mới biến thể (Size: {kich_thuoc}, Màu: {mau_sac}). Dịch vụ kèm: {dich_vu_str}",
            nhan_vien_id=session.get('user_id')
        )
        db.session.add(lich_su)
        flash('Thêm biến thể và dịch vụ kho thành công!', 'success')

    db.session.commit()
    return redirect(url_for('kho_hang.quan_ly_ton_kho'))


@bp_kho_hang.route('/xuat-nhap', methods=['GET', 'POST'])
@kho_hang_required
def quan_ly_xuat_nhap():
    """Thực hiện nghiệp vụ Nhập kho hoặc Xuất kho biến thể sản phẩm gấu bông"""
    if request.method == 'POST':
        bien_the_id = request.form.get('bien_the_id', type=int)
        loai_giao_dich = request.form.get('loai_giao_dich')  # 'Nhập kho' hoặc 'Xuất kho'
        so_luong_thay_doi = request.form.get('so_luong', type=int)
        ghi_chu = request.form.get('ghi_chu', '')
        
        bien_the = BienTheSanPham.query.get_or_404(bien_the_id)
        
        if loai_giao_dich == 'Nhập kho':
            bien_the.so_luong_ton_kho += so_luong_thay_doi
        elif loai_giao_dich == 'Xuất kho':
            if bien_the.so_luong_ton_kho < so_luong_thay_doi:
                flash(f'Số lượng tồn kho không đủ để xuất! Hiện chỉ còn {bien_the.so_luong_ton_kho} sản phẩm.', 'danger')
                return redirect(url_for('kho_hang.quan_ly_xuat_nhap'))
            bien_the.so_luong_ton_kho -= so_luong_thay_doi
        else:
            flash('Loại giao dịch không hợp lệ!', 'danger')
            return redirect(url_for('kho_hang.quan_ly_xuat_nhap'))
            
        # Lưu lịch sử kho
        lich_su = LichSuKho(
            bien_the_san_pham_id=bien_the.id,
            loai_giao_dich=loai_giao_dich,
            so_luong_thay_doi=so_luong_thay_doi,
            so_luong_ton_sau_cung=bien_the.so_luong_ton_kho,
            ghi_chu=ghi_chu,
            nhan_vien_id=session.get('user_id')
        )
        db.session.add(lich_su)
        db.session.commit()
        
        flash(f'Thực hiện giao dịch "{loai_giao_dich}" thành công cho sản phẩm!', 'success')
        return redirect(url_for('kho_hang.quan_ly_ton_kho'))
        
    danh_sach_bien_the = BienTheSanPham.query.all()
    lich_su_giao_dich = LichSuKho.query.order_by(LichSuKho.ngay_tao.desc()).limit(20).all()
    
    return render_template(
        'quan_tri/quan_ly_xuat_nhap.html',
        danh_sach_bien_the=danh_sach_bien_the,
        lich_su_giao_dich=lich_su_giao_dich
    )