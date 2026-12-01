import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from datetime import datetime
from co_so_du_lieu.ket_noi_database import db
from mo_hinh.san_pham import SanPhamGauBong, DanhMuc, BienTheSanPham, DanhGiaSanPham
from mo_hinh.dich_vu_qua_tang import DichVuQuaTang  # Import model dịch vụ quà tặng từ database
from mo_hinh.dich_vu_qua_tang import KhuyenMai  # Import model mã giảm giá

# Khởi tạo Blueprint cho phân hệ sản phẩm
bp_san_pham = Blueprint('san_pham', __name__, url_prefix='/san-pham')

@bp_san_pham.route('/', methods=['GET'])
def danh_sach_san_pham():
    """Hiển thị danh sách sản phẩm gấu bông, có hỗ trợ tìm kiếm và lọc theo danh mục"""
    tu_khoa = request.args.get('tu_khoa', '').strip()
    danh_muc_id = request.args.get('danh_muc_id', type=int)
    
    # Truy vấn cơ bản từ bảng sản phẩm gấu bông
    query = SanPhamGauBong.query
    
    # Lọc theo từ khóa tìm kiếm (tên sản phẩm hoặc mô tả)
    if tu_khoa:
        query = query.filter(SanPhamGauBong.ten_san_pham.ilike(f'%{tu_khoa}%'))
        
    # Lọc theo danh mục sản phẩm nếu có chọn
    if danh_muc_id:
        query = query.filter_by(danh_muc_id=danh_muc_id)
        
    danh_sach_sp = query.all()
    danh_sach_dm = DanhMuc.query.all()
    
    return render_template(
        'khach_hang/danh_sach_san_pham.html',
        danh_sach_sp=danh_sach_sp,
        danh_sach_dm=danh_sach_dm,
        tu_khoa=tu_khoa,
        danh_muc_id=danh_muc_id
    )


@bp_san_pham.route('/trang-chu', methods=['GET'])
@bp_san_pham.route('/home', methods=['GET'])
def trang_chu():
    """Trang chủ hiển thị danh sách sản phẩm nổi bật và các mã giảm giá hiện hành"""
    danh_sach_san_pham = SanPhamGauBong.query.all()
    
    # Truy vấn lấy danh sách mã giảm giá còn hiệu lực từ cơ sở dữ liệu
    try:
        hien_tai = datetime.now()
        danh_sach_voucher = KhuyenMai.query.filter(KhuyenMai.ngay_het_han >= hien_tai).all()
    except Exception:
        danh_sach_voucher = []  # Tránh lỗi nếu bảng khuyến mại chưa được khởi tạo
        
    return render_template(
        'trang_chu.html',
        danh_sach_san_pham=danh_sach_san_pham,
        danh_sach_voucher=danh_sach_voucher
    )


@bp_san_pham.route('/tim-kiem', methods=['GET'])
def tim_kiem_san_pham():
    """Xử lý tìm kiếm sản phẩm từ ô input trên navbar"""
    tu_khoa = request.args.get('q', '').strip()
    
    query = SanPhamGauBong.query
    if tu_khoa:
        query = query.filter(SanPhamGauBong.ten_san_pham.ilike(f'%{tu_khoa}%'))
        
    danh_sach_sp = query.all()
    danh_sach_dm = DanhMuc.query.all()
    
    return render_template(
        'khach_hang/danh_sach_san_pham.html',
        danh_sach_sp=danh_sach_sp,
        danh_sach_dm=danh_sach_dm,
        tu_khoa=tu_khoa
    )


@bp_san_pham.route('/chi-tiet/<int:san_pham_id>', methods=['GET'])
def chi_tiet_san_pham(san_pham_id):
    """Xem chi tiết thông tin gấu bông, các biến thể SKU, dịch vụ quà tặng và đánh giá của khách hàng"""
    san_pham = SanPhamGauBong.query.get_or_404(san_pham_id)
    
    # Lấy danh sách biến thể an toàn
    try:
        danh_sach_bien_the = BienTheSanPham.query.filter_by(san_pham_id=san_pham.id).all()
    except Exception:
        danh_sach_bien_the = []
    
    # Lấy danh sách dịch vụ quà tặng an toàn từ database (trạng thái hoạt động = 1)
    try:
        danh_sach_dich_vu = DichVuQuaTang.query.filter_by(trang_thai=1).all()
    except Exception:
        danh_sach_dich_vu = []

    # Lấy danh sách đánh giá an toàn
    try:
        danh_sach_danh_gia = DanhGiaSanPham.query.filter_by(san_pham_id=san_pham.id).all()
    except Exception:
        danh_sach_danh_gia = []
    
    return render_template(
        'khach_hang/chi_tiet_san_pham.html',
        san_pham=san_pham,
        danh_sach_bien_the=danh_sach_bien_the,
        danh_sach_dich_vu=danh_sach_dich_vu,
        danh_sach_danh_gia=danh_sach_danh_gia
    )


@bp_san_pham.route('/yeu-thich/them/<int:san_pham_id>', methods=['POST', 'GET'])
def them_yeu_thich(san_pham_id):
    """Xử lý thêm sản phẩm vào danh sách yêu thích lưu bằng Session"""
    if 'user_id' not in session:
        flash('Vui lòng đăng nhập để thêm sản phẩm vào danh sách yêu thích!', 'warning')
        return redirect(url_for('tai_khoan.dang_nhap'))
        
    if 'yeu_thich' not in session:
        session['yeu_thich'] = []
        
    if san_pham_id not in session['yeu_thich']:
        session['yeu_thich'].append(san_pham_id)
        session.modified = True
        flash('Đã thêm sản phẩm vào danh sách yêu thích thành công!', 'success')
    else:
        flash('Sản phẩm này đã có trong danh sách yêu thích của bạn!', 'info')
        
    return redirect(url_for('san_pham.chi_tiet_san_pham', san_pham_id=san_pham_id))


@bp_san_pham.route('/yeu-thich/xoa/<int:san_pham_id>', methods=['POST', 'GET'])
def xoa_yeu_thich(san_pham_id):
    """Xóa sản phẩm khỏi danh sách yêu thích trong Session"""
    if 'yeu_thich' in session and san_pham_id in session['yeu_thich']:
        session['yeu_thich'].remove(san_pham_id)
        session.modified = True
        flash('Đã xóa sản phẩm khỏi danh sách yêu thích!', 'success')
    return redirect(url_for('tai_khoan.tai_khoan_cua_toi'))


@bp_san_pham.route('/danh-gia/<int:san_pham_id>', methods=['POST'])
def gui_danh_gia(san_pham_id):
    """Khách hàng gửi đánh giá và nhận xét về sản phẩm gấu bông sau khi mua"""
    if 'user_id' not in session:
        flash('Vui lòng đăng nhập để gửi đánh giá sản phẩm!', 'warning')
        return redirect(url_for('tai_khoan.dang_nhap'))
        
    so_sao = request.form.get('so_sao', type=int)
    noi_dung = request.form.get('noi_dung', '').strip()
    
    if not so_sao or so_sao < 1 or so_sao > 5:
        flash('Số sao đánh giá phải từ 1 đến 5 sao!', 'danger')
        return redirect(url_for('san_pham.chi_tiet_san_pham', san_pham_id=san_pham_id))
        
    try:
        moi_danh_gia = DanhGiaSanPham(
            san_pham_id=san_pham_id,
            nguoi_dung_id=session['user_id'],
            so_sao=so_sao,
            noi_dung=noi_dung
        )
        
        db.session.add(moi_danh_gia)
        db.session.commit()
        
        flash('Cảm ơn bạn đã gửi đánh giá sản phẩm!', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Có lỗi xảy ra khi gửi đánh giá, vui lòng thử lại sau!', 'danger')
        
    return redirect(url_for('san_pham.chi_tiet_san_pham', san_pham_id=san_pham_id))