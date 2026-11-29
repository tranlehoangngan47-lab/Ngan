import json
from pathlib import Path
import pandas as pd
ROOT=Path('data/public_fundamentals/multi_period');OUT=Path('outputs/public_fundamentals')
docs=pd.read_csv(ROOT/'documents.csv');asof=json.loads((ROOT/'asof_summary.json').read_text());ocr=json.loads((ROOT/'core_ocr_summary.json').read_text())
periods={'FPT':{'2026-10-28':'2026-09-30','2026-08-21':'2026-06-30','2026-07-27':'2026-06-30','2026-04-24':'2026-03-31','2026-03-19':'2025-12-31','2026-01-26':'2025-12-31'},'HPG':{'2026-10-29':'2026-09-30','2026-08-28':'2026-06-30','2026-07-30':'2026-06-30','2026-04-29':'2026-03-31'}}
docs['period_end']=[periods[r.symbol][r.source_listed_update_date] for r in docs.itertuples()]
docs=docs.sort_values(['symbol','period_end','source_listed_update_date']);docs['listing_version_order']=docs.groupby(['symbol','period_end']).cumcount()+1
docs['revision_history_certified']=False;docs.to_csv(ROOT/'version_index.csv',index=False,encoding='utf-8-sig')
summary={'downloaded_documents':len(docs),'issuers':sorted(docs.symbol.unique()),'issuer_period_groups':int(docs.groupby(['symbol','period_end']).ngroups),'groups_with_multiple_listed_versions':int(docs.groupby(['symbol','period_end']).size().gt(1).sum()),'additional_FPT_core_pages_ocr':sum(r['pages_covered'] for r in ocr),'FPT_financial_periods_prepared':asof['periods'],'FPT_price_rows_with_research_features':asof['rows_with_financial_snapshot'],'accounting_identities_passed':asof['accounting_identities_passed'],'asof_check':asof['no_future_join_check'],'training_eligible_snapshots':0,'deployment_changed':False}
(OUT/'multi_period_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
lines=['MỞ RỘNG BÁO CÁO NHIỀU KỲ VÀ GHÉP THEO THỜI ĐIỂM','',json.dumps(summary,indent=2,ensure_ascii=False),'',
 'Đã tải 6 báo cáo FPT và 4 báo cáo HPG. Các bản quý, kiểm toán/soát xét cùng kỳ được lưu riêng, không ghi đè.',
 'Đã OCR thêm 10 trang đầu mỗi báo cáo FPT quý I và II/2026. Chỉ xử lý phần bảng chính trong lượt này, chưa OCR toàn bộ thuyết minh.',
 'Đã đối chiếu ảnh trang 4/6 của báo cáo quý II và trang 4 quý I; các trường khác qua kiểm tra đẳng thức kế toán, chưa coi toàn bộ là đã kiểm tra trực quan.',
 'Bộ thử FPT gồm tổng tài sản, nợ, vốn chủ sở hữu, tài sản/nợ ngắn hạn; thêm tỷ lệ nợ/tài sản và thanh toán hiện hành.',
 'Ghép backward as-of theo ngày khả dụng sau ngày cập nhật trên trang doanh nghiệp. Không gán ngược dữ liệu vào ngày cuối quý.',
 'Bản soát xét/kiểm toán cùng kỳ được lập chỉ mục riêng. Bảng thử hiện chỉ dùng ba bản quý FPT, chưa tự thay bằng bản soát xét.',
 'HPG có lớp văn bản nhưng có chữ/số lỗi từ bản nguồn; không coi có text là dữ liệu chuẩn. Chưa ghép số HPG vào bảng tài chính.',
 'Chưa xác minh đầy đủ phiên bản gốc và lịch sử chỉnh sửa; cờ training_eligible vẫn False. Bảng as-of chỉ phục vụ chuẩn bị/thử nghiệm theo giả định ngày nguồn.',
 'Chưa huấn luyện lại và chưa thay Accuracy hoặc mô hình dashboard.', '',
 'TỆP CHÍNH',
 'data/public_fundamentals/multi_period/version_index.csv',
 'data/public_fundamentals/multi_period/financial_feature_snapshots.csv',
 'data/public_fundamentals/multi_period/financial_asof_research.csv', '',
 'Nguồn: https://fpt.com/vi/nha-dau-tu/thong-tin-cong-bo',
 'Nguồn: https://www.hoaphat.com.vn/quan-he-co-dong/bao-cao-tai-chinh']
(OUT/'multi_period_report.txt').write_text('\n'.join(lines),encoding='utf-8');print(json.dumps(summary))
