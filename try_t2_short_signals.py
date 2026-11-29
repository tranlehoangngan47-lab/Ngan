"""Causal short-price-action features and temporal model comparison for T+2."""
import os
os.environ.setdefault('OMP_NUM_THREADS','4')
import json,joblib
from pathlib import Path
import numpy as np,pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier,VotingClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score,balanced_accuracy_score,roc_auc_score
from long_horizon import XGBClassifier
from expanded_features import FEATURES as BASE

OUT=Path('outputs/t2_short_signals')
EXTRA=['body_ratio','upper_wick_ratio','lower_wick_ratio','close_location','opening_gap','intraday_return','ret2','ret3','volume_ratio5','signed_volume5','reversal3','range_expansion5']

def add_short(f):
 f=f.sort_values(['symbol','date']).copy();g=f.groupby('symbol',sort=False);prev=g.close.shift();span=f.high-f.low
 f['body_ratio']=(f.close-f.open)/f.close
 f['upper_wick_ratio']=(f.high-f[['open','close']].max(axis=1))/f.close
 f['lower_wick_ratio']=(f[['open','close']].min(axis=1)-f.low)/f.close
 f['close_location']=((f.close-f.low)/span.replace(0,np.nan)).where(span.ne(0),.5)
 f['opening_gap']=f.open/prev-1;f['intraday_return']=f.close/f.open-1
 f['ret2']=f.close/g.close.shift(2)-1;f['ret3']=f.close/g.close.shift(3)-1
 v5=g.volume.transform(lambda s:s.rolling(5).mean());f['volume_ratio5']=f.volume/v5.replace(0,np.nan)
 signed=np.sign(f.close-prev)*f.volume
 f['signed_volume5']=signed.groupby(f.symbol,sort=False).transform(lambda s:s.rolling(5).sum())/(v5*5).replace(0,np.nan)
 mean3=g.close.transform(lambda s:s.rolling(3).mean());f['reversal3']=f.close/mean3-1
 f['range_expansion5']=span/span.groupby(f.symbol,sort=False).transform(lambda s:s.rolling(5).mean()).replace(0,np.nan)
 f[EXTRA]=f[EXTRA].replace([np.inf,-np.inf],np.nan).astype('float32');return f

def factory(name):
 if name=='logistic43':return make_pipeline(StandardScaler(),LogisticRegression(C=.05,max_iter=300))
 if name=='xgb43':return XGBClassifier(n_estimators=150,max_depth=3,min_child_weight=100,reg_lambda=30,learning_rate=.04,subsample=.8,colsample_bytree=.8,n_jobs=4,random_state=42)
 if name=='blend43':return VotingClassifier([('hgb',factory('hgb43')),('xgb',factory('xgb43'))],voting='soft')
 return HistGradientBoostingClassifier(max_iter=100,max_depth=6 if name=='hgb43_deep' else 3,max_leaf_nodes=31 if name=='hgb43_deep' else 15,min_samples_leaf=200,l2_regularization=30,learning_rate=.05,early_stopping=False,random_state=42)

def metrics(y,p,t):return {'accuracy':accuracy_score(y,p>=t),'balanced_accuracy':balanced_accuracy_score(y,p>=t),'auc':roc_auc_score(y,p)}

def main():
 OUT.mkdir(exist_ok=True);f=pd.read_pickle('outputs/expanded/features.pkl')
 # Prefix invariance verifies the additional features do not inspect future bars.
 one=f[f.symbol.eq('FPT')].sort_values('date').tail(200)
 a=add_short(one);b=add_short(one.iloc[:120]);assert np.allclose(a.iloc[:120][EXTRA],b[EXTRA],equal_nan=True)
 f=add_short(f);dates=sorted(f.date.unique())
 entry=f[['symbol','date','open','quality_ok']].rename(columns={'date':'entry_date','open':'entry_open','quality_ok':'entry_quality'})
 exit=f[['symbol','date','close','quality_ok']].rename(columns={'date':'target_date','close':'target_close','quality_ok':'target_quality'})
 features=BASE+EXTRA;g=f.loc[f.eligible&f[features].notna().all(axis=1),['symbol','date']+features].copy();del f
 g['entry_date']=g.date.map(dict(zip(dates[:-1],dates[1:])));g['target_date']=g.date.map(dict(zip(dates[:-3],dates[3:])))
 g=g.merge(entry,on=['symbol','entry_date'],how='left',validate='many_to_one').merge(exit,on=['symbol','target_date'],how='left',validate='many_to_one')
 g=g[g.entry_quality.eq(True)&g.target_quality.eq(True)&g.entry_open.gt(0)&g.target_close.gt(0)&g.entry_open.ne(g.target_close)].copy();g['y']=g.target_close.gt(g.entry_open).astype(int)
 names=['hgb31','hgb43','hgb43_deep','xgb43','logistic43'];validation=[];probabilities={name:[] for name in names+['blend43']}
 for year in (2023,2024):
  train=g[g.target_date<f'{year}-01-01'];valid=g[(g.date>=f'{year}-01-01')&(g.target_date<f'{year+1}-01-01')]
  assert train.target_date.max()<valid.date.min()
  sample=train.sample(min(200000,len(train)),random_state=42);fold={}
  for name in names:
   cols=BASE if name=='hgb31' else features;m=factory(name);m.fit(sample[cols],sample.y);p=m.predict_proba(valid[cols])[:,1];fold[name]=p
   probabilities[name].append(pd.DataFrame({'date':valid.date,'y':valid.y,'p':p,'fold':year}));validation.append({'model':name,'fold':year,'train_rows':len(sample),'validation_rows':len(valid),**metrics(valid.y,p,.5)})
   pd.DataFrame(validation).to_csv(OUT/'folds.csv',index=False);print(year,name,round(validation[-1]['balanced_accuracy'],4),flush=True)
  p=(fold['hgb43']+fold['xgb43'])/2;probabilities['blend43'].append(pd.DataFrame({'date':valid.date,'y':valid.y,'p':p,'fold':year}))
 selection=[]
 for name,parts in probabilities.items():
  q=pd.concat(parts);grid=[]
  for threshold in np.linspace(.35,.65,16):
   score=np.mean([balanced_accuracy_score(s.y,s.p>=threshold) for _,s in q.groupby('fold')]);grid.append((score,float(threshold)))
  score,t=max(grid,key=lambda pair:pair[0]);selection.append({'model':name,'threshold':t,'mean_fold_balanced_accuracy':score,**metrics(q.y,q.p,t)})
 selected=max(selection,key=lambda r:r['mean_fold_balanced_accuracy']);pd.DataFrame(selection).to_csv(OUT/'selection.csv',index=False)
 name=selected['model'];threshold=selected['threshold'];cols=BASE if name=='hgb31' else features
 train=g[g.target_date<'2025-01-01'];test=g[(g.date>='2025-01-01')&(g.target_date<='2026-06-30')]
 m=factory(name);m.fit(train[cols],train.y);p=m.predict_proba(test[cols])[:,1]
 old=pd.read_csv('outputs/expanded/t2/test_predictions.csv');paired=test[['symbol','date','y']].merge(old[['symbol','date','y','probability_up']],on=['symbol','date'],suffixes=('_new','_old'),validate='one_to_one');assert len(paired)==len(test);assert paired.y_new.eq(paired.y_old).all()
 report={'selected_model':name,'threshold':threshold,'features':len(cols),'train_rows':len(train),'test_rows':len(test),'previous_test_rows':len(old),'coverage_of_previous_test':len(test)/len(old),'test_status':'Previously examined history; exploratory only','selection':'Two purged temporal folds, mean balanced accuracy; no test-based model selection','new_model':metrics(test.y,p,threshold),'previous_model_same_rows':metrics(paired.y_new,paired.probability_up,.5),'full_coverage_85_met':bool(accuracy_score(test.y,p>=threshold)>=.85),'deployment_changed':False,'causality_prefix_test':'passed'}
 joblib.dump({'model':m,'features':cols,'threshold':threshold,'training_label_cutoff':train.target_date.max(),'entry_offset_sessions':1,'exit_offset_sessions':3},OUT/'candidate.joblib')
 pred=test[['symbol','date','entry_date','target_date','y']].copy();pred['probability_up']=p;pred.to_csv(OUT/'test_predictions.csv',index=False)
 (OUT/'result.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)

if __name__=='__main__':main()
