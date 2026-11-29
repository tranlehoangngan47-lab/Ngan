from pathlib import Path
import json
import pandas as pd
from long_horizon import HORIZONS,BASE
rows=[]
for label,h in HORIZONS.items():
 root=BASE/label;s=json.loads((root/'training_summary.json').read_text());m=pd.read_csv(root/'metrics.csv');r=m[m.model.eq(s['selected_model'])&m.split.eq('test')].iloc[0]
 row={'horizon':label,'sessions':h,'model':s['selected_model'],'threshold':s['threshold'],'historical_accuracy':r.accuracy,'historical_balanced_accuracy':r.balanced_accuracy,'historical_auc':r.roc_auc,'goal_85_met_historical':r.accuracy>=.85}
 p=root/'prospective_metrics.csv'
 if p.exists():
  n=pd.read_csv(p).iloc[0];row.update({'prospective_rows':n.rows,'prospective_accuracy':n.accuracy,'prospective_balanced_accuracy':n.balanced_accuracy,'prospective_auc':n.roc_auc,'goal_85_met_prospective':n.accuracy>=.85})
 rows.append(row)
df=pd.DataFrame(rows);df.to_csv('outputs/accuracy_comparison.csv',index=False)
lines=['KẾT QUẢ TỐI ƯU VÀ BỔ SUNG KỲ HẠN','', 'Quy ước: 1 tuần=5 phiên; 1 tháng=21 phiên; 6 tháng=126 phiên; 1 năm=252 phiên.','Mục tiêu 85% được kiểm tra trên kết quả thực tế; không gán hoặc làm tròn thành kết quả mong muốn.','So sánh 6 cấu hình mỗi kỳ hạn, chọn mô hình và ngưỡng 0,30–0,70 bằng Balanced Accuracy kiểm định.','Các phép so sánh trên giai đoạn đã xem trước là thăm dò; không tuyên bố đó là kiểm tra độc lập mới.','']
for r in rows:
 lines.extend([f"{r['horizon']} ({r['sessions']} phiên): {r['model']}, ngưỡng {r['threshold']:.2f}",f"Lịch sử: Accuracy {r['historical_accuracy']:.2%}, Balanced Accuracy {r['historical_balanced_accuracy']:.2%}, ROC AUC {r['historical_auc']:.4f}; đạt 85%: {r['goal_85_met_historical']}."])
 if 'prospective_accuracy' in r:lines.append(f"Phần dữ liệu sau 30/06/2026: Accuracy {r['prospective_accuracy']:.2%}, Balanced Accuracy {r['prospective_balanced_accuracy']:.2%}; số dòng {r['prospective_rows']}; đạt 85%: {r['goal_85_met_prospective']}.")
 else:lines.append('Chưa đủ kết quả tương lai cho kỳ hạn này trên phần dữ liệu sau 30/06/2026.')
 lines.append('')
lines.extend(['Không lọc theo kết quả kiểm tra để nâng tỷ lệ chính xác. Không đánh đồng xác suất mô hình 85% với Accuracy 85%.','Nhãn kỳ hạn dài chồng lấn; số dòng không độc lập. Phiên đứng giá được loại khỏi bài toán hai lớp.','Quy tắc điều chỉnh giá và danh mục cổ phiếu quá khứ vẫn cần xác minh.'])
Path('KET_QUA_TOI_UU_ACCURACY.txt').write_text('\n'.join(lines),encoding='utf-8');print(df.to_string(index=False))
