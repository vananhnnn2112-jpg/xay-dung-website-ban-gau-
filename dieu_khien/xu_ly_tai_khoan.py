import os
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.utils import secure_filename
from co_so_du_lieu.ket_noi_database import db
from mo_hinh.nguoi_dung import NguoiDung, SoDiaChi
from mo_hinh.san_pham import SanPhamGauBong
from werkzeug.security import generate_password_hash, check_password_hash

# Khởi tạo Blueprint cho phân hệ tài khoản
bp_tai_khoan = Blueprint('tai_khoan', __name__, url_prefix='/tai-khoan')

@bp_tai_khoan.route('/dang-nhap', methods=['GET', 'POST'])
def dang_nhap():
    """Xử lý đăng nhập tài khoản khách hàng hoặc nhân viên/admin (Hỗ trợ cả mật khẩu thô và mã hóa)"""
    if request.method == 'POST':
        tai_khoan_nhap = request.form.get('ten_dang_nhap', '').strip()
        mat_khau = request.form.get('mat_khau', '')
        
        # Tìm người dùng khớp với tên đăng nhập HOẶC email
        user = NguoiDung.query.filter(
            (NguoiDung.ten_dang_nhap == tai_khoan_nhap) | (NguoiDung.email == tai_khoan_nhap)
        ).first()
        
        if user:
            # Kiểm tra trạng thái tài khoản
            trang_thai = getattr(user, 'trang_thai', True)
            if not trang_thai:
                flash('Tài khoản của bạn đã bị khóa!', 'danger')
                return redirect(url_for('tai_khoan.dang_nhap'))
                
            # Kiểm tra mật khẩu linh hoạt (hỗ trợ cả mật khẩu thô lẫn chuỗi hash)
            is_valid_password = False
            try:
                if user.mat_khau and user.mat_khau.startswith(('scrypt:', 'pbkdf2:', '$2b$', '$2a$')):
                    is_valid_password = check_password_hash(user.mat_khau, mat_khau)
                else:
                    is_valid_password = (user.mat_khau == mat_khau)
            except Exception:
                is_valid_password = (user.mat_khau == mat_khau)
                
            if is_valid_password:
                # Lưu thông tin vào session
                session['user_id'] = user.id
                session['ho_ten'] = user.ho_ten
                session['vai_tro'] = user.vai_tro
                
                flash('Đăng nhập thành công!', 'success')
                
                # Phân quyền chuyển hướng dựa theo vai trò
                if user.vai_tro in ['Admin', 'NhanVien']:
                    return redirect(url_for('quan_tri.bang_dieu_khiem'))
                else:
                    return redirect(url_for('trang_chu'))
            else:
                flash('Tên đăng nhập hoặc mật khẩu không chính xác!', 'danger')
        else:
            flash('Tên đăng nhập hoặc mật khẩu không chính xác!', 'danger')
            
    return render_template('khach_hang/dang_nhap.html')


@bp_tai_khoan.route('/dang-ky', methods=['GET', 'POST'])
def dang_ky():
    """Xử lý đăng ký tài khoản khách hàng mới"""
    if request.method == 'POST':
        ten_dang_nhap = request.form.get('ten_dang_nhap', '').strip()
        mat_khau = request.form.get('mat_khau', '')
        ho_ten = request.form.get('ho_ten', '').strip()
        email = request.form.get('email', '').strip()
        so_dien_thoai = request.form.get('so_dien_thoai', '').strip()
        
        # Kiểm tra xem tên đăng nhập hoặc email đã tồn tại chưa
        existing_user = NguoiDung.query.filter((NguoiDung.ten_dang_nhap == ten_dang_nhap) | (NguoiDung.email == email)).first()
        if existing_user:
            flash('Tên đăng nhập hoặc Email đã tồn tại trong hệ thống!', 'danger')
            return redirect(url_for('tai_khoan.dang_ky'))
            
        # Mã hóa mật khẩu trước khi lưu vào CSDL
        hashed_password = generate_password_hash(mat_khau)
        
        moi_nguoi_dung = NguoiDung(
            ten_dang_nhap=ten_dang_nhap,
            mat_khau=hashed_password,
            ho_ten=ho_ten,
            email=email,
            so_dien_thoai=so_dien_thoai,
            vai_tro='KhachHang',
            diem_tich_luy=0,
            trang_thai=True
        )
        
        db.session.add(moi_nguoi_dung)
        db.session.commit()
        
        flash('Đăng ký tài khoản thành công! Vui lòng đăng nhập.', 'success')
        return redirect(url_for('tai_khoan.dang_nhap'))
        
    return render_template('khach_hang/dang_ky.html')


@bp_tai_khoan.route('/dang-xuat')
def dang_xuat():
    """Xử lý đăng xuất tài khoản"""
    session.clear()
    flash('Đã đăng xuất khỏi hệ thống.', 'info')
    return redirect(url_for('tai_khoan.dang_nhap'))


@bp_tai_khoan.route('/ho-so', methods=['GET', 'POST'])
def ho_so_ca_nhan():
    """Quản lý thông tin hồ sơ cá nhân và sổ địa chỉ giao hàng của người dùng"""
    if 'user_id' not in session:
        flash('Vui lòng đăng nhập để truy cập trang cá nhân!', 'warning')
        return redirect(url_for('tai_khoan.dang_nhap'))
        
    user_id = session['user_id']
    nguoi_dung = NguoiDung.query.get_or_404(user_id)
    
    if request.method == 'POST':
        nguoi_dung.ho_ten = request.form.get('ho_ten', '').strip()
        nguoi_dung.so_dien_thoai = request.form.get('so_dien_thoai', '').strip()
        db.session.commit()
        session['ho_ten'] = nguoi_dung.ho_ten # Đồng bộ session tên hiển thị
        
        flash('Cập nhật thông tin cá nhân thành công!', 'success')
        return redirect(url_for('tai_khoan.ho_so_ca_nhan'))
        
    danh_sach_dia_chi = SoDiaChi.query.filter_by(nguoi_dung_id=user_id).all()
    
    return render_template(
        'khach_hang/ho_so_ca_nhan.html',
        nguoi_dung=nguoi_dung,
        danh_sach_dia_chi=danh_sach_dia_chi
    )


@bp_tai_khoan.route('/thong-tin', methods=['GET', 'POST'])
def tai_khoan_cua_toi():
    """Trang xem và cập nhật thông tin tài khoản kèm upload ảnh avatar và danh sách sản phẩm yêu thích từ Session"""
    if 'user_id' not in session:
        flash('Vui lòng đăng nhập để xem thông tin tài khoản!', 'warning')
        return redirect(url_for('tai_khoan.dang_nhap'))
        
    user_id = session['user_id']
    nguoi_dung = NguoiDung.query.get_or_404(user_id)
    
    if request.method == 'POST':
        nguoi_dung.ho_ten = request.form.get('ho_ten', '').strip()
        nguoi_dung.so_dien_thoai = request.form.get('so_dien_thoai', '').strip()
        if hasattr(NguoiDung, 'dia_chi'):
            nguoi_dung.dia_chi = request.form.get('dia_chi', '').strip()
            
        # Xử lý upload ảnh đại diện (Avatar)
        file_anh = request.files.get('avatar')
        if file_anh and file_anh.filename != '':
            filename = secure_filename(file_anh.filename)
            ten_file_moi = f"user_{user_id}_{filename}"
            upload_folder = os.path.join('static', 'uploads', 'avatars')
            
            # Tự động tạo thư mục chứa avatar nếu chưa tồn tại
            os.makedirs(upload_folder, exist_ok=True)
            file_anh.save(os.path.join(upload_folder, ten_file_moi))
            
            nguoi_dung.avatar = ten_file_moi
            
        db.session.commit()
        session['ho_ten'] = nguoi_dung.ho_ten
        flash('Cập nhật thông tin tài khoản và ảnh đại diện thành công!', 'success')
        return redirect(url_for('tai_khoan.tai_khoan_cua_toi'))
        
    # Lấy danh sách sản phẩm yêu thích từ Session
    danh_sach_id = session.get('yeu_thich', [])
    danh_sach_yeu_thich = []
    if danh_sach_id:
        danh_sach_yeu_thich = SanPhamGauBong.query.filter(SanPhamGauBong.id.in_(danh_sach_id)).all()
    
    return render_template(
        'khach_hang/tai_khoan_cua_toi.html',
        nguoi_dung=nguoi_dung,
        danh_sach_yeu_thich=danh_sach_yeu_thich
    )