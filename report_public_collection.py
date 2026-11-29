import json
from pathlib import Path
import pandas as pd

root=Path('data/public_fundamentals');out=Path('outputs/public_fundamentals');out.mkdir(exist_ok=True)
documents=json.loads((root/'financial_documents.json').read_text())
documents=[d for d in documents if any(x in d['document_url'].lower() for x in ('bctn','bao_cao_thuong_nien','ar_fpt','bctc','bc_kqkd','ket_qua_kinh_doanh'))]
disclosures=pd.read_csv(root/'financial_disclosures.csv');facts=pd.read_csv(root/'financial_facts_staging.csv')
index=pd.DataFrame([{k:d.get(k) for k in ['document_url','local_file','pages','text_chars','extraction_status','error_type']} for d in documents]);index.to_csv(out/'document_inventory.csv',index=False)
summary={'method':'Direct public HTTP; no Chrome or account credentials','issuer':'FPT','unique_financial_report_files':int(index.local_file.nunique()),'text_readable_documents':int(index.extraction_status.eq('text_available').sum()),'needs_ocr':int(index.extraction_status.eq('needs_ocr').sum()),'dated_financial_disclosures':len(disclosures),'staged_financial_facts':len(facts),'training_eligible_facts':int(facts.training_eligible.sum()),'macro_direct_http':'ConnectionError; no macro observations fabricated','deployment_changed':False}
(out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
lines=['THU THẬP DỮ LIỆU CÔNG KHAI KHÔNG DÙNG CHROME','',json.dumps(summary,indent=2,ensure_ascii=False),'',
 'Đã tải báo cáo từ website chính thức FPT, loại đường dẫn tải trùng và tài liệu quản trị không thuộc nhóm tài chính.',
 'Danh mục gồm báo cáo thường niên 2020–2025 và tài liệu tài chính/KQKD năm 2026.',
 'Bản scan cần OCR; không điền số liệu đoán vào bảng dữ liệu.',
 'Trang công bố thông tin cung cấp ngày cập nhật từng PDF. Đây là bằng chứng ngày niêm yết tài liệu trên trang, chưa chứng nhận lịch sử bản gốc và mọi lần sửa đổi.',
 'Lưu mốc khả dụng thận trọng từ ngày kế tiếp ngày cập nhật; chưa tự đưa vào train khi chưa xác minh phiên bản.',
 'Bảng financial_facts_staging.csv có 8 giá trị doanh thu, LNTT, LNST, EPS với đơn vị và nguồn.',
 'Số liệu so sánh 2025 được báo cáo 2026 trình bày lại do thay đổi phương pháp hợp nhất. Không gán ngược số sửa đổi vào năm 2025.',
 'Cục Thống kê không kết nối được qua Python trong lượt này; macro_release_pages = 0.',
 'Không thay đổi mô hình hoặc Accuracy dashboard. Đây là pilot một doanh nghiệp, không đại diện toàn thị trường.', '',
 'TỆP DỮ LIỆU',
 'data/public_fundamentals/financial_disclosures.csv',
 'data/public_fundamentals/financial_facts_staging.csv',
 'data/public_fundamentals/financial_documents.json',
 'outputs/public_fundamentals/document_inventory.csv', '',
 'BƯỚC TIẾP: OCR BCTC scan, kiểm chứng bảng và phiên bản, mở rộng nhiều doanh nghiệp rồi mới đánh giá mô hình theo thời gian.',
 'Nguồn: https://fpt.com/vi/nha-dau-tu',
 'Ngày cập nhật: https://fpt.com/vi/nha-dau-tu/thong-tin-cong-bo']
(out/'report.txt').write_text('\n'.join(lines),encoding='utf-8');print(json.dumps(summary))
