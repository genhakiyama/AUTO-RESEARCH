# TIÊU CHÍ CHẤM ĐIỂM BÁO CÁO CỔ PHIẾU VINFAST (VFS)

Một bản nháp chỉ được đánh giá là **PASSED (true)** khi đáp ứng ĐỒNG THỜI tất cả các yêu cầu sau:
1. **Độ mới (Bắt buộc):** Có dữ liệu giá cổ phiếu VFS (giá đóng cửa hoặc giá giao dịch gần nhất, biên độ tăng/giảm %) trong vòng 24–72 giờ gần nhất.
2. **Độ đầy đủ:** Bao gồm ít nhất 3 mục rõ ràng (dạng gạch đầu dòng hoặc bảng):
   - Diễn biến giá & thanh khoản gần nhất trên sàn Nasdaq.
   - Tin tức/sự kiện chính tác động đến giá (doanh số giao xe, báo cáo tài chính, mở rộng thị trường, chính sách xe điện).
   - Nhận định hoặc xu hướng ngắn hạn từ các nguồn tài chính.
3. **Độ tin cậy & Trích dẫn:** Mọi con số về giá, % biến động và sự kiện BẮT BUỘC có URL nguồn gốc đi kèm (ưu tiên Reuters, Bloomberg, Yahoo Finance, CNBC, MarketWatch, CafeF, VnExpress).

Đánh giá **FAILED (false)** nếu:
- Chỉ có tin cũ (trên 1 tuần) mà không có mức giá giao dịch gần nhất.
- Thiếu số liệu giá cụ thể hoặc thiếu link trích dẫn nguồn.