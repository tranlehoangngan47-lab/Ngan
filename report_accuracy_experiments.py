"""Summarize completed experiments without promoting exploratory winners."""
import json
from pathlib import Path
import pandas as pd
root=Path('outputs/accuracy_experiments');rows=[]
for p in sorted(root.glob('*/result.json')):
 r=json.loads(p.read_text());old=pd.read_csv(Path('outputs/expanded')/r['horizon']/'metrics.csv');old=old[old.model.str.contains('refit_2024')&old.split.eq('test')]
 r['previous_accuracy']=float(old.iloc[0].accuracy);rows.append(r)
table=pd.DataFrame(rows)
table.to_csv(root/'comparison.csv',index=False)
lines=['KẾT QUẢ THỬ NGHIỆM TĂNG ACCURACY','',
 'Giữ nguyên nhãn tăng/giảm, mã cổ phiếu và bộ 31 đặc trưng.',
 '6 cấu hình mỗi kỳ hạn: cửa sổ 3/6/toàn bộ năm và độ sâu 3/6.',
 'Mỗi cấu hình dùng 2 năm kiểm định riêng 2023, 2024 (kỳ hạn 1 năm dùng 2022, 2023 để đủ nhãn trước 2025); nhãn huấn luyện hoàn tất trước năm kiểm định.',
 'Tập tìm cấu hình lấy mẫu tối đa 180.000 dòng; mô hình được chọn fit lại toàn bộ nhãn hợp lệ trước 2025 trong cửa sổ.',
 'Giai đoạn 2025–30/06/2026 từng được xem trước: kết quả thăm dò, không phải bằng chứng tương lai độc lập.',
 'Lọc tự tin là bài toán có từ chối dự báo; không tương đương Accuracy toàn thị trường.',
 'Không thay mô hình triển khai chỉ vì kết quả lịch sử tốt hơn.','',table.to_string(index=False)]
(root/'report.txt').write_text('\n'.join(lines),encoding='utf-8')
print(table.to_string(index=False))
