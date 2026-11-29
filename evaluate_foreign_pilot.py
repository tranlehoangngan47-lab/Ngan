"""Exploratory T+2 ablation on three symbols; not a market-wide result."""
import json,joblib
from pathlib import Path
import pandas as pd,numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score,balanced_accuracy_score,roc_auc_score
from additional_features import foreign_daily

def main():
 root=Path('outputs/source_verification');f=pd.read_pickle('outputs/expanded/features.pkl');dates=sorted(f.date.unique())
 entry_map=dict(zip(dates[:-1],dates[1:]));exit_map=dict(zip(dates[:-3],dates[3:]));f=f[f.symbol.isin(['FPT','MBB','HPG'])].copy()
 entry=f[['symbol','date','open','quality_ok']].rename(columns={'date':'entry_date','open':'entry_open','quality_ok':'entry_quality'})
 exit=f[['symbol','date','close','quality_ok']].rename(columns={'date':'target_date','close':'target_close','quality_ok':'target_quality'})
 g=f[f.date.ge('2026-07-01')&f.eligible].merge(foreign_daily(),on=['symbol','date'],how='inner',validate='one_to_one');g['entry_date']=g.date.map(entry_map);g['target_date']=g.date.map(exit_map)
 g=g.merge(entry,on=['symbol','entry_date'],how='left',validate='many_to_one').merge(exit,on=['symbol','target_date'],how='left',validate='many_to_one');g=g[g.entry_quality.eq(True)&g.target_quality.eq(True)&g.entry_open.gt(0)&g.target_close.gt(0)&g.entry_open.ne(g.target_close)].copy();g['y']=g.target_close.gt(g.entry_open).astype(int)
 b=joblib.load('outputs/expanded/t2/model.joblib');assert b['training_label_cutoff']<'2026-07-01'
 g['base_probability']=b['model'].predict_proba(g[b['features']])[:,1]
 g['net_volume_ratio']=(g.totalBuyVolume-g.totalSellVolume)/g.volume.replace(0,np.nan);g['buy_sell_imbalance']=(g.totalBuyVolume-g.totalSellVolume)/(g.totalBuyVolume+g.totalSellVolume).replace(0,np.nan)
 extra=['net_volume_ratio','buy_sell_imbalance'];g[extra]=g[extra].replace([np.inf,-np.inf],np.nan);g=g.dropna(subset=extra)
 train=g[g.target_date<'2026-09-01'];test=g[g.date>='2026-09-01'];assert train.target_date.max()<test.date.min()
 rows=[]
 for name,cols in [('base_probability_only',['base_probability']),('base_plus_foreign',['base_probability','net_volume_ratio','buy_sell_imbalance'])]:
  model=make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=300));model.fit(train[cols],train.y);p=model.predict_proba(test[cols])[:,1]
  rows.append({'variant':name,'train_rows':len(train),'test_rows':len(test),'test_dates':test.date.nunique(),'accuracy':accuracy_score(test.y,p>=.5),'balanced_accuracy':balanced_accuracy_score(test.y,p>=.5),'auc':roc_auc_score(test.y,p)})
 p=test.base_probability.to_numpy();rows.append({'variant':'frozen_t2_model','train_rows':0,'test_rows':len(test),'test_dates':test.date.nunique(),'accuracy':accuracy_score(test.y,p>=.5),'balanced_accuracy':balanced_accuracy_score(test.y,p>=.5),'auc':roc_auc_score(test.y,p)})
 result=pd.DataFrame(rows);result.to_csv(root/'foreign_pilot_ablation.csv',index=False)
 report={'scope':'3-symbol exploratory pilot; overlapping labels; not full-market evidence','training_last_target':train.target_date.max(),'test_first_signal':test.date.min(),'test_last_target':test.target_date.max(),'cutoff_chosen':'Fixed 2026-09-01; no tuning using this pilot test','deployment_changed':False,'results':rows}
 (root/'foreign_pilot_evaluation.json').write_text(json.dumps(report,indent=2));print(result.to_string(index=False),flush=True)

if __name__=='__main__':main()
