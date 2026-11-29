"""Document measured source coverage and model results, including absent inputs."""
import json
from pathlib import Path
import pandas as pd
root=Path('outputs/additional_data')
manifest=json.loads((root/'manifest.json').read_text())
coverage=pd.read_csv(root/'source_coverage.csv');results=pd.read_csv(root/'comparison.csv')
lines=['BỔ SUNG DỮ LIỆU HUẤN LUYỆN','',
 'Đã dùng: 31 đặc trưng ban đầu + 54 đặc trưng của 9 chỉ số = 85 đầu vào.',
 'Mỗi chỉ số thêm ret1, ret20, ret60, vol20, volume_ratio20 và cờ có dữ liệu.',
 'Chỉ số mới có ít lịch sử có thể chưa cung cấp tín hiệu học được trước mốc huấn luyện; không coi số cột là số nguồn hữu ích.',
 'Mô hình xử lý giá trị thiếu trực tiếp, không kéo ngược dữ liệu mới về quá khứ.',
 'Đã chuẩn hóa khối ngoại hiện có: giữ ảnh chụp cuối ngày, không cộng số tích lũy trong phiên.',
 'Khối ngoại mới có ảnh chụp ngày gần nhất, chưa đủ lịch sử nhãn hoàn tất để đưa vào train hoặc chứng minh cải thiện.',
 '88 cột có thể xây trong mô-đun gồm 3 cột khối ngoại; thực tế train chỉ dùng 85 cột.',
 '', 'ĐỘ PHỦ CHỈ SỐ',coverage.to_string(index=False),'', 'KẾT QUẢ',results.to_string(index=False),'',
 'Chưa có nguồn lịch sử point-in-time đủ độ phủ cho báo cáo tài chính, EPS/P/E/P/B, tự doanh, tin tức, vĩ mô.',
 'Không thay số thiếu bằng 0 hoặc dùng giá trị hiện tại cho các năm quá khứ.',
 'Với dữ liệu tài chính cần ngày công bố và bản gốc; với vĩ mô cần ngày phát hành và phiên bản dữ liệu; với tin tức cần thời điểm xuất bản.',
 'Giá điều chỉnh sự kiện quyền vẫn chưa được xác minh. Không cam kết Accuracy 85%.',
 'Kết quả trên giai đoạn đã xem là thăm dò, không phải kiểm định tương lai độc lập. Mô hình triển khai chưa thay đổi.',
 'Nguồn: https://developers.dnse.com.vn/docs/dnse/market-data/',
 'Nguồn OHLC: https://developers.dnse.com.vn/docs/dnse/get-ohlc-history/',
 'Nguồn khối ngoại: https://developers.dnse.com.vn/docs/dnse/get-foreign-trading/',
 '', 'Chạy: python additional_features.py', 'Huấn luyện: python train_additional.py', 'Báo cáo: python report_additional_data.py']
(root/'report.txt').write_text('\n'.join(lines),encoding='utf-8')
print('Saved outputs/additional_data/report.txt')
