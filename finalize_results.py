from pathlib import Path
import json,platform
import pandas as pd
OUT=Path('outputs');eq=pd.read_csv(OUT/'simulation_equity.csv');summary=pd.read_csv(OUT/'simulation_summary.csv')
for i,r in summary.iterrows():
 g=eq[(eq.strategy==r.strategy)&eq.round_trip_cost.eq(r.round_trip_cost)].sort_values('date');summary.loc[i,'max_drawdown']=(g.equity/g.equity.cummax().clip(lower=1)-1).min()
summary.to_csv(OUT/'simulation_summary.csv',index=False)
metrics=pd.read_csv(OUT/'metrics.csv');training=json.loads((OUT/'training_summary.json').read_text());quality=json.loads(Path('data/dnse_market/quality_summary.json').read_text());live=json.loads(Path('data/dnse_live/scoring_status.json').read_text());stream=json.loads(Path('data/dnse_live/stream_status.json').read_text())
training['label']='Next market session up/down, conditional on a non-flat close; unchanged closes excluded'
training['limitations']=['Price adjustment not independently verified','Current instrument universe may omit delisted companies','Probabilities conditional on non-flat target and not calibrated','Historical selection and quality filters constrain generalization','Theoretical simulation is not an executable Vietnamese cash-equity strategy']
(OUT/'training_summary.json').write_text(json.dumps(training,indent=2),encoding='utf-8')
r=metrics[(metrics.model==training['selected_model'])&metrics.split.eq('test')].iloc[0]
report=f'''KẾT QUẢ HOÀN THIỆN BẢN MẪU CÔNG NGHỆ TÀI CHÍNH

Đề tài: Ứng dụng Machine Learning và chỉ báo kỹ thuật dự báo xu hướng cổ phiếu Việt Nam.
Phạm vi: danh mục DNSE hiện tại gồm 1.519 cổ phiếu HOSE, HNX, UPCoM.

DỮ LIỆU NGHIÊN CỨU
Thời gian: 02/01/2020–30/06/2026. Số mã có dữ liệu: {quality['symbols_with_bars']}.
Số dòng chuẩn hóa: {quality['rows']:,}; số dòng OHLCV không đạt: {quality['quality_failures']:,}.
2.196 nến trùng ngày được cách ly. Không nội suy dữ liệu. Cửa sổ đầu vào và ngày nhãn phải hợp lệ.

THỰC NGHIỆM
Huấn luyện: {training['train_rows']:,} dòng trước 2024; kiểm định: {training['validation_rows']:,} dòng năm 2024.
Kiểm tra: {training['test_rows']:,} dòng năm 2025–30/06/2026.
So sánh Logistic Regression, HistGradientBoosting, Random Forest, XGBoost và mô hình chỉ dùng giá/khối lượng.
Chọn mô hình bằng tập kiểm định: {training['selected_model']}.
Balanced Accuracy kiểm tra: {r.balanced_accuracy:.2%}; Accuracy: {r.accuracy:.2%}; ROC AUC: {r.roc_auc:.4f}.
Đã bổ sung kiểm định cuốn chiếu các năm 2022, 2023, ma trận nhầm lẫn, đối chiếu xác suất,
kết quả theo mã và năm, giải thích SHAP toàn cục/cục bộ và độ quan trọng hoán vị.

MÔ PHỎNG
Mua giá mở cửa phiên sau tín hiệu, bán cuối cùng phiên; danh mục đồng trọng số, từ tiền mặt.
Ngưỡng cố định 55%; chi phí hai chiều giả định 0,1%, 0,3%, 0,5%.
Kết quả tín hiệu sau phí đều âm trong mô phỏng này; không kết luận mô hình tạo lợi nhuận.
Không mô hình hóa T+, hàng chờ lệnh, giới hạn giá, vốn, thuế/phí thực tế và tác động thị trường.
Đây là mô phỏng lý thuyết, không phải chiến lược thực thi.

CẬP NHẬT VÀ KẾT NỐI
Đã tải REST sau nghiên cứu cho 1.519 mã, không có yêu cầu lỗi.
Nến hoàn tất gần nhất: {live['last_bar_date']}; {live['symbols']} mã đủ điều kiện dự báo.
WebSocket đã xác thực và đăng ký toàn bộ danh mục. Chưa nhận sự kiện trong kiểm tra ngoài giờ.
Dịch vụ giám sát kết nối và đối soát REST một lần sau 18 giờ mỗi ngày trong tuần khi đang chạy.
Nếu tắt máy hoặc đóng tiến trình, dịch vụ dừng; đây không phải dịch vụ đám mây.

ĐIỀU KIỆN CHƯA THỂ TỰ XÁC MINH
Quy tắc điều chỉnh quyền, quyền sử dụng dữ liệu tại DSC và danh mục mã hủy niêm yết quá khứ.
Các giới hạn này được hiển thị trong dashboard; bản mẫu chưa được công nhận là hệ thống vận hành đầu tư.

KIỂM THỬ
Đã kiểm tra cú pháp, không sử dụng tương lai trong đặc trưng, loại cửa sổ có dòng lỗi,
không trùng mã/ngày, ranh giới thời gian nhãn, miền xác suất, lọc dashboard, tìm kiếm rỗng và chế độ cập nhật.

MỞ DASHBOARD: chạy run_dashboard.cmd, mở http://127.0.0.1:8501
DỊCH VỤ DỮ LIỆU: chạy run_data_service.cmd; Ctrl+C để dừng.
'''
Path('KET_QUA_HOAN_THIEN.txt').write_text(report,encoding='utf-8')
print('Final report written')
