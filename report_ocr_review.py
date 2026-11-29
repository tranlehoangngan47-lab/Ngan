import csv,json
from pathlib import Path
ROOT=Path('data/public_fundamentals');OCR=ROOT/'ocr';FOLDER=OCR/'FPT_e32a7edba4e40fd0';OUT=Path('outputs/public_fundamentals');OUT.mkdir(exist_ok=True)
summary=json.loads((OCR/'summary.json').read_text());balance=json.loads((FOLDER/'balance_review_summary.json').read_text());income=json.loads((FOLDER/'income_review_summary.json').read_text())
reviewed=list(csv.DictReader(open(ROOT/'financial_facts_reviewed.csv',encoding='utf-8-sig')))
report={'documents':len(summary),'pages_processed':sum(r['pages'] for r in summary),'recognized_lines':sum(r['recognized_lines'] for r in summary),'lines_below_90pct_model_confidence':sum(r['lines_below_90pct_confidence'] for r in summary),'balance_values_extracted':balance['extracted_balance_values'],'income_values_extracted':income['extracted_values'],'checks_passed':balance['checks_passed']+income['checks_passed'],'checks_requiring_review':balance['checks_requiring_review']+income['checks_requiring_review'],'visually_checked_financial_facts':len(reviewed),'training_changed':False}
(OUT/'ocr_review_summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
lines=['KẾT QUẢ OCR VÀ ĐỐI CHIẾU BÁO CÁO SCAN','',json.dumps(report,indent=2,ensure_ascii=False),'',
 'Đã lưu ảnh từng trang, văn bản OCR, hộp vị trí chữ và điểm tin cậy mô hình.',
 'Điểm tin cậy OCR không phải xác suất toàn bộ số liệu hoặc báo cáo đúng.',
 'Đã kiểm tra trực quan các trang 3–7 của BCTC hợp nhất quý III/2026.',
 'Các đẳng thức kiểm tra gồm tổng tài sản = nợ phải trả + vốn chủ sở hữu, tổng các khoản mục, doanh thu thuần, lợi nhuận và phân bổ lợi nhuận.',
 '61 kiểm tra đạt trên các bảng đã chọn không chứng nhận mọi ô trong 58 trang.',
 'Bảng financial_facts_reviewed.csv gồm 7 chỉ tiêu kỳ hiện tại có đơn vị và trang nguồn.',
 'Chưa ghép vào train: mới một doanh nghiệp/một kỳ, chưa chứng nhận toàn bộ lịch sử phiên bản và ngày công bố gốc.',
 'Mốc ngày cập nhật tài liệu trên website doanh nghiệp: 28/10/2026; mốc khả dụng thận trọng lưu là 29/10/2026. Không dùng ngày ký 22/10 làm ngày thị trường biết thông tin.',
 'Số liệu so sánh trong các bản trình bày khác nhau có thể dùng phương pháp hợp nhất khác; không ghép chéo mà không xác minh.',
 '', 'TỆP CHÍNH',
 'data/public_fundamentals/financial_facts_reviewed.csv',
 'data/public_fundamentals/ocr/summary.json',
 'data/public_fundamentals/ocr/numeric_candidates.csv',
 'data/public_fundamentals/ocr/FPT_e32a7edba4e40fd0/balance_rows.csv',
 'data/public_fundamentals/ocr/FPT_e32a7edba4e40fd0/income_rows.csv',
 '', 'BƯỚC TIẾP: mở rộng nhiều kỳ/nhiều doanh nghiệp, kiểm tra phiên bản và ghép theo thời điểm khả dụng trước khi đánh giá mô hình.']
(OUT/'ocr_review.txt').write_text('\n'.join(lines),encoding='utf-8');print(json.dumps(report))
