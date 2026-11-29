import os
os.environ.setdefault('OMP_NUM_THREADS','4')
import sys,json,joblib
from pathlib import Path
sys.path.insert(0,str(Path('.model_deps').resolve()))
import numpy as np,pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import balanced_accuracy_score,roc_auc_score,brier_score_loss,confusion_matrix
from train_market import features,FEATURES
OUT=Path('outputs')
def main():
 base=pd.read_pickle(OUT/'research_features.pkl');bundle=joblib.load(OUT/'model.joblib');m=bundle['model']
 # Additional historical folds are diagnostics; never used to re-select on test.
 folds=[]
 for year in [2022,2023]:
  tr=base[(base.date<f'{year}-01-01')&(base.next_date<f'{year}-01-01')];va=base[(base.date>=f'{year}-01-01')&(base.next_date<f'{year+1}-01-01')]
  model=HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=15,l2_regularization=10,random_state=42).fit(tr[FEATURES],tr.target)
  p=model.predict_proba(va[FEATURES])[:,1];folds.append({'validation_year':year,'train_rows':len(tr),'validation_rows':len(va),'balanced_accuracy':balanced_accuracy_score(va.target,p>=.5),'roc_auc':roc_auc_score(va.target,p)})
 pd.DataFrame(folds).to_csv(OUT/'walk_forward.csv',index=False);print('Walk forward done',flush=True)
 test=base[base.date>='2025-01-01'];p=m.predict_proba(test[FEATURES])[:,1]
 cal=pd.DataFrame({'probability':p,'actual':test.target.to_numpy()});cal['bin']=pd.cut(cal.probability,np.linspace(0,1,11),include_lowest=True)
 cal.groupby('bin',observed=True).agg(predicted=('probability','mean'),actual=('actual','mean'),count=('actual','size')).to_csv(OUT/'calibration.csv')
 pd.DataFrame(confusion_matrix(test.target,p>=.5),index=['Actual down','Actual up'],columns=['Predicted down','Predicted up']).to_csv(OUT/'confusion_matrix.csv')
 q=pd.read_csv(OUT/'test_predictions.csv');q['year']=q.date.str[:4];periods=[]
 for year,g in q.groupby('year'):periods.append({'year':year,'rows':len(g),'balanced_accuracy':balanced_accuracy_score(g.target,g.probability_up>=.5),'brier_score':brier_score_loss(g.target,g.probability_up)})
 pd.DataFrame(periods).to_csv(OUT/'metrics_by_year.csv',index=False)
 import shap
 sample=test.sample(min(500,len(test)),random_state=42);explainer=shap.TreeExplainer(m);values=explainer(sample[FEATURES]);sv=values.values
 if sv.ndim==3:sv=sv[:,:,1]
 pd.DataFrame({'feature':FEATURES,'mean_absolute_shap':np.abs(sv).mean(axis=0)}).sort_values('mean_absolute_shap',ascending=False).to_csv(OUT/'shap_global.csv',index=False)
 local=[]
 latest=test.sort_values('date').groupby('symbol').tail(1);v=explainer(latest[FEATURES]);vals=v.values[:,:,1] if v.values.ndim==3 else v.values
 for (_,r),contributions in zip(latest.iterrows(),vals):
  for col,value,contribution in zip(FEATURES,r[FEATURES],contributions):local.append({'symbol':r.symbol,'date':r.date,'feature':col,'value':value,'contribution':contribution})
 pd.DataFrame(local).to_csv(OUT/'shap_local.csv',index=False);print('SHAP done',flush=True)
 # Reconstruct all eligible sessions, including unchanged closes, for simulation.
 raw=pd.read_csv('data/dnse_market/prices_daily_all.csv');allf=[]
 for symbol,g in raw.groupby('symbol',sort=False):
  g=features(g);g['next_open']=g.open.shift(-1);g['next_volume']=g.volume.shift(-1);allf.append(g)
 f=pd.concat(allf,ignore_index=True);dates=sorted(raw.date.unique());nxt=dict(zip(dates[:-1],dates[1:]));f=f[(f.date>='2025-01-01')&f.eligible&f.next_quality_ok&f.next_date.eq(f.date.map(nxt))&f[FEATURES].notna().all(axis=1)&(f.next_volume>0)].copy()
 f['p']=m.predict_proba(f[FEATURES])[:,1];f['intraday_return']=f.groupby('symbol').close.transform(lambda x:x) # replaced using aligned next closes below
 next_close={(s,d):v for s,d,v in raw[['symbol','date','close']].itertuples(index=False,name=None)}
 f['trade_return']=[next_close[(s,d)]/o-1 for s,d,o in zip(f.symbol,f.next_date,f.next_open)]
 curves=[];summaries=[]
 for cost in [.001,.003,.005]:
  for name,mask in [('signal_p055',f.p>=.55),('all_eligible',pd.Series(True,index=f.index))]:
   g=f.loc[mask];daily=g.groupby('next_date').trade_return.mean().reindex(sorted(f.next_date.unique()),fill_value=0);counts=g.groupby('next_date').size().reindex(daily.index,fill_value=0)
   # Daily rebalance from cash, equal weights among selected names; round-trip cost each trading day.
   net=daily-cost*(counts>0);equity=(1+net).cumprod();drawdown=equity/equity.cummax().clip(lower=1)-1
   for d,r,e in zip(net.index,net,equity):curves.append({'date':d,'strategy':name,'round_trip_cost':cost,'net_return':r,'equity':e})
   summaries.append({'strategy':name,'round_trip_cost':cost,'trades':len(g),'days':len(daily),'total_return':equity.iloc[-1]-1,'max_drawdown':drawdown.min(),'mean_daily_return':net.mean()})
 pd.DataFrame(curves).to_csv(OUT/'simulation_equity.csv',index=False);pd.DataFrame(summaries).to_csv(OUT/'simulation_summary.csv',index=False)
 (OUT/'simulation_assumptions.json').write_text(json.dumps({'execution':'Next-session open to same-session close; daily equal weight; cash on no signals','threshold':.55,'round_trip_costs':[.001,.003,.005],'limitations':['Theoretical only; T+ settlement, price limits, order queues and actual liquidity execution not modeled','Historical survivorship bias and adjustment uncertainty remain','No overnight position or leverage','Not an executable Vietnamese cash-equity strategy']},indent=2),encoding='utf-8')
 print('Simulation done',flush=True)
if __name__=='__main__':main()
