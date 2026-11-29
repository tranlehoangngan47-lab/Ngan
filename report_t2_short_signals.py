import json
from pathlib import Path
import pandas as pd
root=Path('outputs/t2_short_signals');r=json.loads((root/'result.json').read_text())
old=pd.read_csv('outputs/expanded/t2/test_predictions.csv',usecols=['symbol','date'])
r['previous_test_rows']=len(old);r['coverage_of_previous_test']=r['test_rows']/len(old)
(root/'result.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
lines=['THỬ NGHIỆM T+2 VỚI ĐẶC TRƯNG NGẮN HẠN','',
 'Nhãn giữ nguyên: tín hiệu sau đóng cửa, mua mở cửa phiên kế tiếp và so sánh với đóng cửa ngày hàng về T+2.',
 'Thêm 12 đặc trưng: thân nến, bóng trên/dưới, vị trí đóng cửa, gap mở cửa, lợi suất trong phiên, lợi suất 2/3 phiên, khối lượng/TB5, áp lực khối lượng có dấu 5 phiên, độ lệch SMA3, biên độ/TB5.',
 'So sánh HGB 31 đặc trưng, HGB 43 đặc trưng hai độ sâu, XGBoost, Logistic Regression và tổ hợp HGB/XGBoost.',
 'Tìm mô hình trên tối đa 200.000 mẫu mỗi fold. Hai fold 2023 và 2024, nhãn train hoàn tất trước ngày bắt đầu fold.',
 'Chọn mô hình/ngưỡng bằng Balanced Accuracy trung bình qua các fold; bản được chọn fit lại toàn bộ nhãn hợp lệ trước 2025.',
 'Tập 2025–30/06/2026 từng được xem trước, kết quả chỉ mang tính thăm dò.',
 'Đặc trưng mới qua kiểm tra: thêm quan sát tương lai không thay đổi giá trị đã tính ở quá khứ.', '',
 json.dumps(r,indent=2,ensure_ascii=False),'',
 'BẢNG CHỌN MÔ HÌNH',pd.read_csv(root/'selection.csv').to_string(index=False),'',
 'Không thay mô hình dashboard. Chưa chứng minh lợi nhuận sau phí/thuế hoặc tính khả thi khớp lệnh.',
 'Giá điều chỉnh chưa được xác minh; danh mục hiện tại có thiên lệch sống sót; nhãn chồng lấn.']
(root/'report.txt').write_text('\n'.join(lines),encoding='utf-8');print('Saved outputs/t2_short_signals/report.txt')
