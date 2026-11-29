"""Probe historical retention and compare independent existing price snapshots."""
import json,time
from pathlib import Path
from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
from concurrent.futures import ThreadPoolExecutor
import numpy as np,pandas as pd
from market_config import client

OUT=Path('outputs/source_verification')

def compare_prices():
 old=pd.read_csv('data/prices_daily.csv').rename(columns={'ticker':'symbol'})
 new=pd.read_csv('data/dnse_alltime/prices_daily_all.csv',usecols=['symbol','date','close','volume','quality_ok'])
 common=old[['symbol','date','close','volume']].merge(new,on=['symbol','date'],suffixes=('_easystock','_dnse'),validate='one_to_one')
 common=common[common.quality_ok&common.close_easystock.gt(0)&common.close_dnse.gt(0)].copy()
 common['price_ratio']=common.close_dnse/common.close_easystock
 common['relative_price_difference']=common.price_ratio-1
 common['volume_matches']=common.volume_easystock.eq(common.volume_dnse)
 common.to_csv(OUT/'matched_prices.csv',index=False)
 summary=common.groupby('symbol').agg(rows=('date','size'),first_date=('date','min'),last_date=('date','max'),median_ratio=('price_ratio','median'),min_ratio=('price_ratio','min'),max_ratio=('price_ratio','max'),median_abs_difference=('relative_price_difference',lambda s:s.abs().median()),fraction_over_1pct=('relative_price_difference',lambda s:s.abs().gt(.01).mean()),volume_match_fraction=('volume_matches','mean'))
 summary.to_csv(OUT/'price_comparison_by_symbol.csv')
 common[common.relative_price_difference.abs().gt(.05)].sort_values('relative_price_difference',key=lambda s:s.abs(),ascending=False).head(500).to_csv(OUT/'largest_price_disagreements.csv',index=False)
 return {'matched_rows':len(common),'symbols':int(common.symbol.nunique()),'median_absolute_relative_difference':float(common.relative_price_difference.abs().median()),'fraction_price_difference_over_1pct':float(common.relative_price_difference.abs().gt(.01).mean()),'interpretation':'Differences alone do not prove corporate-action adjustment; snapshots have different retrieval dates. No prices modified.'}

def probe(item):
 symbol,date=item;start=datetime.fromisoformat(date).replace(tzinfo=ZoneInfo('Asia/Ho_Chi_Minh'));end=start+timedelta(days=1)
 try:
  status,body=client().get_foreign_trading(symbol=symbol,board_id='G1',from_date=int(start.timestamp()),to_date=int(end.timestamp())-1,limit=1,order='DESC')
  body=json.loads(body) if isinstance(body,str) else body
  (OUT/'foreign_raw'/f'{symbol}_{date}.json').write_text(json.dumps({'symbol':symbol,'requested_date':date,'retrieved_utc':datetime.now(timezone.utc).isoformat(),'status':status,'body':body}),encoding='utf-8')
  rows=body.get('foreigners',[]) if isinstance(body,dict) else [];times=[str(r.get('time','')) for r in rows]
  return {'symbol':symbol,'requested_date':date,'http_status':status,'rows':len(rows),'returned_time':times[0] if times else None,'matches_requested_day':bool(times and all(t.startswith(date) for t in times))}
 except Exception as exc:return {'symbol':symbol,'requested_date':date,'error_type':type(exc).__name__}
 finally:time.sleep(.2)

def main():
 (OUT/'foreign_raw').mkdir(parents=True,exist_ok=True)
 dates=['2020-06-30','2023-06-30','2025-06-30','2026-07-01','2026-11-19','2026-11-20']
 with ThreadPoolExecutor(max_workers=3) as pool:probes=list(pool.map(probe,[(s,d) for s in ['FPT','MBB','HPG'] for d in dates]))
 table=pd.DataFrame(probes);table.to_csv(OUT/'foreign_retention_probes.csv',index=False)
 price=compare_prices();(OUT/'price_comparison_summary.json').write_text(json.dumps(price,indent=2))
 lines=['XÁC MINH NGUỒN TRƯỚC KHI BỔ SUNG HUẤN LUYỆN','', 'ĐỐI CHIẾU GIÁ',json.dumps(price,indent=2,ensure_ascii=False),'',
 'Đối chiếu dữ liệu EasyStock tải 02/11/2026 và DNSE tải sau đó. Chênh lệch có thể do điều chỉnh hồi tố, nguồn hoặc lỗi; chưa kết luận nguyên nhân.',
 'Không ghép giá hai nguồn và không tự suy hệ số điều chỉnh từ tỷ lệ giá.','', 'THỬ LỊCH SỬ KHỐI NGOẠI',table.to_string(index=False),'',
 'Mỗi lần hỏi một ngày, chỉ lấy snapshot cuối cùng trong ngày; kiểm tra timestamp trả về đúng ngày hỏi.',
 'Phản hồi rỗng không chứng minh không có giao dịch khối ngoại. Không điền rỗng bằng 0.',
 'Nếu có dữ liệu lịch sử đúng ngày, mới lập kế hoạch backfill theo ngày và giới hạn gọi API.',
 'Tài liệu OHLC DNSE chưa xác nhận hệ số điều chỉnh quyền. Cần nguồn giá điều chỉnh hoặc lịch sử sự kiện quyền được xác minh.',
 'Dữ liệu bổ sung phải có ngày công bố/khả dụng. Chưa huấn luyện lại khi chưa xác minh nguồn.',
 'Nguồn: https://developers.dnse.com.vn/docs/dnse/get-ohlc-history/',
 'Nguồn: https://developers.dnse.com.vn/docs/dnse/get-foreign-trading/',
 'Nguồn: https://easystock.vn/easystock-download.html']
 (OUT/'report.txt').write_text('\n'.join(lines),encoding='utf-8')
 print(json.dumps(price),flush=True);print(table.to_string(index=False),flush=True)

if __name__=='__main__':main()
