# Kiểm tra dữ liệu tải ngày 02/11/2026

- 30/30 mã tải thành công, tổng 46.845 dòng trong khoảng 02/01/2020–30/06/2026.
- Không có cặp `(ticker, date)` trùng, không có ô trống, không có giá/khối lượng âm; không phát hiện giá `high/low` mâu thuẫn với `open/close` theo dung sai 0,01 nghìn đồng.
- 25 mã có 1.618 phiên như FPT. ACB có 1.613 phiên, BSR và VIB có 1.611 phiên. Các ngày thiếu cần được giữ nguyên và xác minh trước khi nội suy hoặc kết luận là lỗi.
- SSB bắt đầu từ 20/04/2021 trong nguồn; VPL bắt đầu từ 09/06/2025. Theo báo cáo thường niên VPL, cổ phiếu giao dịch từ 13/05/2025; do đó nguồn này thiếu 19 phiên của VPL từ 13/05 đến trước 09/06/2025 (đếm theo lịch giao dịch FPT).
- Có 7 dòng khối lượng bằng 0: BSR ngày 07/01/2025 và GVR trong 6 phiên từ 09/03 đến 16/03/2020. Cần kiểm tra trạng thái giao dịch/sự kiện nguồn trước khi dùng các dòng này để tính đặc trưng khối lượng.
- Nguồn EasyStock không trình bày rõ ở trang tải quy tắc điều chỉnh giá do cổ tức, chia tách. Chưa xác nhận chuỗi giá là giá gốc hay giá điều chỉnh theo từng thời điểm. Cần đối chiếu sự kiện doanh nghiệp và giá với nguồn được DSC chấp thuận trước khi báo cáo kết quả mô hình hoặc sử dụng vận hành.
- BSR có dữ liệu từ 2020 trong tệp nhưng chỉ chuyển sang HOSE ngày 17/01/2025. Nếu nghiên cứu nghiêm ngặt các phiên thuộc HOSE/VN30, cần đánh dấu giai đoạn trước và sau chuyển sàn, không coi mọi dòng BSR là phiên VN30.

Nguồn tham chiếu: [EasyStock OHLCV](https://easystock.vn/easystock-download.html), [báo cáo thường niên VPL](https://static2.vietstock.vn/vietstock/2026/3/31/20260330___vpl___bao_cao_thuong_nien_2025_vie.pdf), [thông báo niêm yết BSR của HOSE](https://static2.vietstock.vn/vietstock/2025/1/17/20250117_tcbc_niem_yet_co_phieu_bsr_17_1.pdf).
