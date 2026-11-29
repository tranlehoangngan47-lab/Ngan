"""Non-destructive training-data audit. Price jumps are review flags, not corrections."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

OUT=Path('outputs/data_audit')

def main():
 OUT.mkdir(parents=True,exist_ok=True)
 f=pd.read_csv('data/dnse_alltime/prices_daily_all.csv').sort_values(['symbol','date'])
 g=f.groupby('symbol',sort=False)
 f['previous_date']=g.date.shift();f['previous_close']=g.close.shift()
 f['calendar_gap_days']=(pd.to_datetime(f.date)-pd.to_datetime(f.previous_date)).dt.days
 f['close_return']=f.close/f.previous_close-1
 f['overnight_gap']=f.open/f.previous_close-1
 f['intraday_return']=f.close/f.open-1
 f['large_move_review']=f.previous_close.gt(0)&f.close.gt(0)&f.close_return.abs().ge(.25)
 # Generic screening threshold, not exchange price-limit enforcement.
 f['large_gap_review']=f.previous_close.gt(0)&f.open.gt(0)&f.overnight_gap.abs().ge(.25)
 flags=f[f.large_move_review|f.large_gap_review]
 cols=['symbol','date','previous_date','previous_close','open','high','low','close','volume','quality_ok','calendar_gap_days','close_return','overnight_gap','intraday_return','large_move_review','large_gap_review']
 flags[cols].to_csv(OUT/'price_jumps_to_review.csv',index=False)
 f[~f.quality_ok][cols].to_csv(OUT/'invalid_ohlcv.csv',index=False)
 coverage=g.agg(rows=('date','size'),first_date=('date','min'),last_date=('date','max'),bad_rows=('quality_ok',lambda s:int((~s).sum())),zero_volume_rows=('volume',lambda s:int(s.eq(0).sum())))
 coverage=coverage.join(flags.groupby('symbol').size().rename('jump_review_rows')).fillna({'jump_review_rows':0})
 coverage.to_csv(OUT/'coverage_by_symbol.csv')
 latest=f.date.max()
 summary={'rows':len(f),'symbols':int(f.symbol.nunique()),'first_date':f.date.min(),'last_date':latest,'duplicate_symbol_dates':int(f.duplicated(['symbol','date']).sum()),'invalid_ohlcv_rows':int((~f.quality_ok).sum()),'zero_volume_rows':int(f.volume.eq(0).sum()),'price_jump_review_rows':len(flags),'price_jump_symbols':int(flags.symbol.nunique()),'symbols_not_at_latest_date':int(coverage.last_date.lt(latest).sum()),'gaps_over_30_calendar_days':int(f.calendar_gap_days.gt(30).sum()),'adjustment_status':'Unverified: no historical corporate-action factors supplied by this OHLC endpoint documentation','jump_policy':'Review only; never infer or apply adjustment factors solely from observed price changes','universe_status':'Current instrument universe; delisted securities completeness unverified'}
 (OUT/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
 lines=['BƯỚC 1 — KIỂM TRA DỮ LIỆU HUẤN LUYỆN','',json.dumps(summary,indent=2,ensure_ascii=False),'',
 'Ngưỡng biến động 25% chỉ dùng sàng lọc, không phải kiểm tra biên độ sàn.',
 'So sánh với quan sát trước của cùng mã; khoảng nghỉ dài được ghi riêng.',
 'Không tự điều chỉnh giá, xóa biến động lớn hoặc điền ngày thiếu.',
 'Giá không đổi và khối lượng 0 cần phân biệt với lỗi dữ liệu.',
 'Để xác minh giá điều chỉnh cần lịch sử sự kiện quyền và hệ số từ nguồn có tài liệu rõ ràng.',
 'Nguồn: https://developers.dnse.com.vn/docs/dnse/get-ohlc-history/',
 'Danh mục API: https://developers.dnse.com.vn/docs/dnse/market-data/',
 'Bước kế tiếp: so sánh cửa sổ huấn luyện trên cùng tập kiểm định theo thời gian; không tuyên bố dữ liệu đã điều chỉnh.']
 (OUT/'report.txt').write_text('\n'.join(lines),encoding='utf-8')
 assert summary['duplicate_symbol_dates']==0
 assert flags[['large_move_review','large_gap_review']].any(axis=1).all()
 print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
