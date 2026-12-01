/**
 * Xử lý các hiệu ứng tương tác cho Gấu Bông Shop
 */
document.addEventListener("DOMContentLoaded", function () {
    // 1. Hiệu ứng thông báo khi bấm nút "Xem chi tiết" hoặc "Mua hàng"
    const buttons = document.querySelectorAll(".card-product .btn");
    buttons.forEach(btn => {
        btn.addEventListener("click", function (e) {
            // Hiệu ứng phóng to nhẹ khi bấm
            this.style.transform = "scale(0.95)";
            setTimeout(() => {
                this.style.transform = "scale(1)";
            }, 150);
        });
    });

    // 2. Tự động ẩn thanh thông báo "Super Sale" trên cùng sau khi cuộn trang hoặc bấm nút đóng (nếu có)
    let lastScrollTop = 0;
    const topBar = document.querySelector(".top-banner-bar");
    
    if (topBar) {
        window.addEventListener("scroll", function () {
            let scrollTop = window.pageYOffset || document.documentElement.scrollTop;
            if (scrollTop > 100) {
                topBar.style.opacity = "0.95";
            } else {
                topBar.style.opacity = "1";
            }
        });
    }
document.addEventListener("DOMContentLoaded", function () {
    // 1. Hiệu ứng tương tác click cho các nút bấm trên Navbar (Giỏ hàng, Đăng nhập, Tìm kiếm)
    const interactiveButtons = document.querySelectorAll(".nav-link, .btn-login-custom, .btn-pink-custom, .cart-btn");
    
    interactiveButtons.forEach(button => {
        button.addEventListener("mousedown", function () {
            this.style.transform = "scale(0.95)";
        });
        button.addEventListener("mouseup", function () {
            this.style.transform = "scale(1)";
        });
        button.addEventListener("mouseleave", function () {
            this.style.transform = "scale(1)";
        });
    });

    // 2. Hiệu ứng thu nhỏ hoặc tạo bóng đổ cho Navbar khi cuộn chuột xuống dưới
    const navbar = document.querySelector(".navbar-custom");
    if (navbar) {
        window.addEventListener("scroll", function () {
            if (window.scrollY > 50) {
                navbar.style.boxShadow = "0 4px 20px rgba(255, 101, 132, 0.15)";
                navbar.style.paddingTop = "10px";
                navbar.style.paddingBottom = "10px";
            } else {
                navbar.style.boxShadow = "0 2px 10px rgba(0,0,0,0.05)";
                navbar.style.paddingTop = "15px";
                navbar.style.paddingBottom = "15px";
            }
        });
    }
});
    // 3. Hiệu ứng tìm kiếm nhanh sản phẩm
    const searchInput = document.querySelector("input[name='q']");
    if (searchInput) {
        searchInput.addEventListener("focus", function () {
            this.parentElement.style.boxShadow = "0 0 10px rgba(231, 76, 60, 0.3)";
        });
        searchInput.addEventListener("blur", function () {
            this.parentElement.style.boxShadow = "none";
        });
    }
});