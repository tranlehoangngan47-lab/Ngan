"""Research ranking model: top-5 forward return versus eligible equal-weight benchmark."""
from pathlib import Path
import json,numpy as np,pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from expanded_features import FEATURES
OUT=Path('outputs/ranking_research');OUT.mkdir(exist_ok=True)
def main():
 f=pd.read_pickle('data/dnse_alltime/normalized/features_clean.pkl').sort_values(['date','symbol']);dates=sorted(f.date.unique());h=5;lookup=f[['symbol','date','close','quality_ok']].rename(columns={'date':'target_date','close':'target_close','quality_ok':'target_quality'});g=f.copy();g['target_date']=g.date.map(dict(zip(dates[:-h],dates[h:])));g=g.merge(lookup,on=['symbol','target_date'],how='left',validate='many_to_one');g=g[g.eligible&g.target_quality.eq(True)&g.target_close.gt(0)&g.target_close.ne(g.close)&g[FEATURES].notna().all(axis=1)].copy();g['future_return']=g.target_close/g.close-1
 train=g[g.target_date<'2025-01-01'];test=g[(g.date>='2025-01-01')&(g.target_date<='2026-06-30')];train=train.sample(min(200000,len(train)),random_state=42).sort_values(['date','symbol']);m=HistGradientBoostingRegressor(max_iter=150,max_leaf_nodes=15,min_samples_leaf=150,l2_regularization=20,learning_rate=.05,early_stopping=False,random_state=42);m.fit(train[FEATURES],train.future_return);test=test.copy();test['score']=m.predict(test[FEATURES]);rows=[]
 for date,day in test.groupby('date'):
  day=day.sort_values('score',ascending=False);top=day.head(5);rows.append({'date':date,'top5_return':top.future_return.mean(),'benchmark_return':day.future_return.mean(),'top5_count':len(top)})
 daily=pd.DataFrame(rows);summary={'horizon':'1 week','train_rows':len(train),'test_rows':len(test),'test_days':len(daily),'top5_mean_return':float(daily.top5_return.mean()),'benchmark_mean_return':float(daily.benchmark_return.mean()),'top5_hit_rate':float((daily.top5_return>0).mean()),'benchmark_hit_rate':float((daily.benchmark_return>0).mean()),'top5_cumulative_simple':float(daily.top5_return.sum()),'benchmark_cumulative_simple':float(daily.benchmark_return.sum()),'deployment_changed':False,'costs_included':False,'status':'INVALID_FOR_INVESTMENT_USE','reason':'Unverified price adjustment; top-5 forward returns contain extreme corporate-action-like jumps; verify adjusted prices before ranking evaluation'};daily.to_csv(OUT/'daily.csv',index=False);(OUT/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))
if __name__=='__main__':main()
