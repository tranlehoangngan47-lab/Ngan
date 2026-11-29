import json
from pathlib import Path
import pandas as pd
ROOT=Path('data/public_fundamentals/multi_period');OUT=Path('outputs/public_fundamentals')
archive=json.loads((ROOT/'fpt_archive_download_summary.json').read_text());work=json.loads((ROOT/'fpt_archive_workload.json').read_text());pooled=json.loads((ROOT/'pooled_summary.json').read_text());readiness=pd.read_csv(ROOT/'training_readiness.csv')
summary={'downloaded_FPT_financial_records':archive['downloaded_records'],'FPT_first_release':archive['first_release'],'FPT_last_release':archive['last_release'],'archived_pdf_pages':work['total_pdf_pages'],'core_pages_requiring_ocr':work['core_pages_requiring_ocr'],'prepared_issuers':pooled['issuers'],'prepared_snapshots':pooled['snapshots'],'price_rows_with_prepared_snapshot':pooled['rows_with_snapshot'],'HPG_accounting_checks_passed':sum(r['difference_vnd']==0 for r in pooled['HPG_accounting_checks']),'deployment_changed':False}
(OUT/'extended_collection_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
lines=['TIẾN ĐỘ MỞ RỘNG BCTC VÀ BỘ GHÉP THEO THỜI ĐIỂM','',json.dumps(summary,indent=2,ensure_ascii=False),'',
 'HPG: đã OCR lại 21 trang đầu bảng chính của 3 báo cáo quý, không dựa vào lớp text lỗi. Mẫu Q1/Q2 dùng mã tổng tài sản 270; Q3 dùng 280, đã kiểm tra ảnh trước khi ánh xạ.',
 'Các kỳ FPT/HPG đã chuẩn bị: 3 quý năm 2026 mỗi doanh nghiệp. Đây là 6 snapshot tài chính, không phải hàng trăm báo cáo độc lập.',
 '286 dòng giá có snapshot tài chính chỉ là việc ghép cùng số liệu quý vào nhiều ngày, không làm tăng số lần công bố độc lập.',
 'Danh mục FPT các năm cũ được đọc từ dữ liệu công khai nhúng trong trang chính thức. Trường actualPublishedAt là ngày doanh nghiệp khai báo, không suy từ tên file.',
 'Tải đủ 70 PDF, lưu SHA-256; chưa coi toàn bộ 3258 trang là đã trích số liệu. Mới kiểm kê 8 trang đầu mỗi tài liệu; 494 trang trong phạm vi kiểm kê cần OCR.',
 'Ngày doanh nghiệp khai báo và lịch sử thay đổi nội dung file là hai việc khác nhau. Ngày đã có bằng chứng nguồn, lịch sử phiên bản file vẫn chưa chứng nhận đầy đủ.', '',
 'ĐỘ SẴN SÀNG CỦA BỘ TÀI CHÍNH ĐÃ CHUẨN BỊ',readiness.to_string(index=False),'',
 'Bộ này chưa đủ đánh giá tài chính trên toàn thị trường hoặc mô hình dài hạn: chỉ 2 mã; 6 tháng có rất ít nhãn đã hoàn tất, 12 tháng chưa có.',
 '70 PDF lịch sử vừa tải sẽ giúp mở rộng quá khứ sau bước OCR, ánh xạ chỉ tiêu, kiểm tra kế toán và ghép theo từng phiên bản công bố.',
 'Không thay mô hình dashboard và không báo Accuracy tài chính mới.', '',
 'TỆP CHÍNH',
 'data/public_fundamentals/multi_period/fpt_downloaded_archive.csv',
 'data/public_fundamentals/multi_period/fpt_archive_text_inventory.csv',
 'data/public_fundamentals/multi_period/pooled_financial_snapshots.csv',
 'data/public_fundamentals/multi_period/pooled_financial_asof_research.csv',
 'data/public_fundamentals/multi_period/training_readiness.csv']
(OUT/'extended_collection_report.txt').write_text('\n'.join(lines),encoding='utf-8');print(json.dumps(summary))
