"""Exploratory risk/coverage audit; never select deployment thresholds on test data."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score,balanced_accuracy_score

ROOT=Path('outputs/expanded')

def main():
 rows=[]
 for key in ('1w','1m','6m','12m'):
  folder=ROOT/key;p=pd.read_csv(folder/'test_predictions.csv')
  threshold=json.loads((folder/'training_summary.json').read_text())['threshold']
  for confidence in (0,.55,.60,.65,.70,.75,.80,.85,.90,.95):
   # Symmetric probability filter, separate from the trained decision threshold.
   mask=np.maximum(p.probability_up,1-p.probability_up)>=confidence
   s=p[mask];pred=s.probability_up.ge(threshold)
   rows.append({'horizon':key,'minimum_raw_confidence':confidence,'rows':len(s),'coverage':len(s)/len(p),'dates':s.date.nunique(),'accuracy':accuracy_score(s.target_long,pred) if len(s) else None,'balanced_accuracy':balanced_accuracy_score(s.target_long,pred) if len(s) and s.target_long.nunique()==2 else None,'up_fraction':s.target_long.mean(),'predicted_up_fraction':pred.mean(),'majority_accuracy':max(s.target_long.mean(),1-s.target_long.mean()) if len(s) else None})
 out=ROOT/'accuracy_target_audit';out.mkdir(exist_ok=True)
 result=pd.DataFrame(rows);result.to_csv(out/'risk_coverage.csv',index=False)
 lines=['KIỂM TRA MỤC TIÊU ACCURACY 85%', '',
 'Phân tích thăm dò trên tập lịch sử đã xem, không phải kiểm định độc lập.',
 'Lọc theo xác suất thô chưa hiệu chỉnh; 0.85 không đồng nghĩa đúng 85%.',
 'Chỉ số sau lọc phải đi kèm tỷ lệ bao phủ, số ngày và tỷ lệ lớp.',
 'Không dùng kết quả này để chọn ngưỡng triển khai.', '']
 lines.append(result.to_string(index=False))
 (out/'report.txt').write_text('\n'.join(lines),encoding='utf-8')
 print(result.to_string(index=False))

if __name__=='__main__':main()
