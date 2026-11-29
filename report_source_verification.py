import json
from pathlib import Path
import pandas as pd
out=Path('outputs/source_verification')
prices=json.loads((out/'price_comparison_summary.json').read_text())
pilot=json.loads((out/'foreign_pilot_summary.json').read_text())
evaluation=json.loads((out/'foreign_pilot_evaluation.json').read_text())
lines=['KẾT QUẢ BƯỚC XÁC MINH VÀ BỔ SUNG DỮ LIỆU','',
 f"Đã đối chiếu {prices['matched_rows']:,} quan sát giá của {prices['symbols']} mã giữa EasyStock và DNSE.",
 f"Chênh lệch tuyệt đối tương đối trung vị: {prices['median_absolute_relative_difference']:.4%}.",
 f"Tỷ lệ quan sát lệch trên 1%: {prices['fraction_price_difference_over_1pct']:.2%}.",
 'Hai bộ có ngày tải khác nhau; chênh lệch không chứng minh nguồn nào đã điều chỉnh quyền đúng. Không sửa giá huấn luyện.', '',
 f"Khối ngoại thử nghiệm: {pilot['available_symbol_days']}/{pilot['expected_symbol_days']} quan sát, {pilot['dates']} phiên, {pilot['first_date']}–{pilot['last_date']}.",
 'Mã: FPT, MBB, HPG. Snapshot tích lũy cuối ngày, không cộng các ảnh chụp trong phiên.',
 'Các ngày mẫu 2020, 2023, 2025 trả rỗng; không suy rộng thành kết luận mọi ngày trước 2026 đều không có dữ liệu.', '',
 'THỬ NGHIỆM T+2',pd.DataFrame(evaluation['results']).to_string(index=False),'',
 'Train dùng nhãn hoàn tất trước 01/09/2026, test dùng tín hiệu sau mốc này. Mô hình nền chỉ học nhãn trước 2025.',
 '117 mẫu train, 158 mẫu test trong 54 ngày: quy mô nhỏ, chỉ 3 mã, nhãn chồng lấn, kết quả thăm dò.',
 'Bản base_probability_only có Balanced Accuracy 50%: Accuracy gần 69% không chứng minh khả năng phân biệt hai lớp.',
 'Bổ sung khối ngoại chưa cho thấy cải thiện trên pilot. Giữ nguyên mô hình dashboard. Mục tiêu 85% chưa đạt.', '',
 'BƯỚC TIẾP THEO',
 'Mở rộng lịch sử khối ngoại cho nhiều mã và nhiều trạng thái thị trường trước khi đánh giá lại.',
 'Đối chiếu giá với hệ số/sự kiện quyền được công bố; không suy hệ số chỉ từ giá hai nguồn.',
 'Chưa thể xác nhận dữ liệu tài chính/vĩ mô point-in-time nếu không có ngày công bố và phiên bản.',
 'Script: verify_source_history.py, backfill_foreign_pilot.py, evaluate_foreign_pilot.py.',
 'Nguồn: https://developers.dnse.com.vn/docs/dnse/get-foreign-trading/',
 'Nguồn: https://developers.dnse.com.vn/docs/dnse/get-ohlc-history/']
(out/'step_result.txt').write_text('\n'.join(lines),encoding='utf-8');print('Saved outputs/source_verification/step_result.txt')
