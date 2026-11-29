"""T+2 scenario: after-close signal, next-session open entry, T+2 close exit."""
import os
os.environ.setdefault('OMP_NUM_THREADS','4')
import json,joblib
from pathlib import Path
import numpy as np,pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score,balanced_accuracy_score,roc_auc_score,confusion_matrix
from expanded_features import FEATURES

OUT=Path('outputs/expanded/t2')

def score(frame,bundle):
 latest=frame[frame.date.eq(frame.date.max())&frame.eligible&frame[FEATURES].notna().all(axis=1)].copy()
 latest['probability_up']=bundle['model'].predict_proba(latest[FEATURES])[:,1]
 latest['direction']=np.where(latest.probability_up.ge(.5),'Tang','Giam')
 latest['horizon_sessions']=3
 # Estimates only: exchange/settlement holidays are not yet known to this calendar.
 latest['estimated_entry_date']=(pd.to_datetime(latest.date)+pd.offsets.BDay(1)).dt.strftime('%Y-%m-%d')
 latest['estimated_target_date']=(pd.to_datetime(latest.date)+pd.offsets.BDay(3)).dt.strftime('%Y-%m-%d')
 latest[['symbol','date','close','volume','probability_up','direction','horizon_sessions','estimated_entry_date','estimated_target_date']].to_csv(OUT/'deployment_predictions.csv',index=False)
 return len(latest)

def main(score_only=False):
 OUT.mkdir(parents=True,exist_ok=True)
 frame=pd.read_pickle('outputs/expanded/features.pkl')
 if score_only:
  print('T+2 forecasts:',score(frame,joblib.load(OUT/'deployment_model.joblib')),flush=True);return
 dates=sorted(frame.date.unique());entry_map=dict(zip(dates[:-1],dates[1:]));exit_map=dict(zip(dates[:-3],dates[3:]))
 entry=frame[['symbol','date','open','quality_ok']].rename(columns={'date':'entry_date','open':'entry_open','quality_ok':'entry_quality'})
 exit=frame[['symbol','date','close','quality_ok']].rename(columns={'date':'target_date','close':'target_close','quality_ok':'target_quality'})
 g=frame.loc[frame.eligible&frame[FEATURES].notna().all(axis=1),['symbol','date']+FEATURES].copy();g['entry_date']=g.date.map(entry_map);g['target_date']=g.date.map(exit_map)
 g=g.merge(entry,on=['symbol','entry_date'],how='left',validate='many_to_one').merge(exit,on=['symbol','target_date'],how='left',validate='many_to_one')
 g=g[g.entry_quality.eq(True)&g.target_quality.eq(True)&g.entry_open.gt(0)&g.target_close.gt(0)&g.entry_open.ne(g.target_close)].copy();g['y']=g.target_close.gt(g.entry_open).astype(int)
 assert (g.date<g.entry_date).all() and (g.entry_date<g.target_date).all()
 train=g[g.target_date<'2025-01-01'];test=g[(g.date>='2025-01-01')&(g.target_date<='2026-06-30')]
 assert train.target_date.max()<test.date.min()
 def model():return HistGradientBoostingClassifier(max_iter=100,max_depth=3,max_leaf_nodes=15,min_samples_leaf=200,l2_regularization=30,learning_rate=.05,early_stopping=False,random_state=42)
 m=model();m.fit(train[FEATURES],train.y);p=m.predict_proba(test[FEATURES])[:,1]
 bundle={'model':m,'features':FEATURES,'threshold':.5,'name':'hgb_t2_next_open','training_label_cutoff':train.target_date.max(),'entry_offset_sessions':1,'exit_offset_sessions':3,'settlement_sessions':2}
 joblib.dump(bundle,OUT/'model.joblib')
 metrics={'model':bundle['name'],'split':'test','rows':len(test),'accuracy':accuracy_score(test.y,p>=.5),'balanced_accuracy':balanced_accuracy_score(test.y,p>=.5),'roc_auc':roc_auc_score(test.y,p)}
 pd.DataFrame([metrics]).to_csv(OUT/'metrics.csv',index=False)
 pred=test[['symbol','date','entry_date','target_date','entry_open','target_close','y']].copy();pred['probability_up']=p;pred.to_csv(OUT/'test_predictions.csv',index=False)
 pd.DataFrame(confusion_matrix(test.y,p>=.5)).to_csv(OUT/'confusion_matrix.csv',index=False)
 pd.DataFrame([{'symbol':symbol,'rows':len(s),'accuracy':accuracy_score(s.y,s.probability_up>=.5)} for symbol,s in pred.groupby('symbol')]).to_csv(OUT/'metrics_by_symbol.csv',index=False)
 summary={'selected_model':bundle['name'],'threshold':.5,'feature_count':31,'train_rows':len(train),'test_rows':len(test),'training_label_cutoff':train.target_date.max(),'label':'Next market-session open to close of its T+2 settlement day; flat returns excluded','entry_offset_sessions':1,'exit_offset_sessions':3,'settlement_sessions':2,'selection':'Fixed HGB parameters; no parameter or threshold optimization on this test','test_status':'Previously examined historical period; exploratory scenario, not untouched forward test','limitations':['Close on T+2 is not the first afternoon executable price','Not a profit forecast after fees, taxes, slippage or price limits','Current settlement scenario applied retrospectively; pre-August2022 trading availability differed','Estimated dates use weekdays and do not remove unknown holidays','Source price adjustments unverified'],'accuracy_goal':.85,'goal_achieved':bool(metrics['accuracy']>=.85)}
 (OUT/'training_summary.json').write_text(json.dumps(summary,indent=2))
 print('Research T+2:',json.dumps(metrics),flush=True)
 deployed=model();deployed.fit(g[FEATURES],g.y)
 bundle.update(model=deployed,deployment=True,training_label_cutoff=g.target_date.max(),deployment_fit_rows=len(g));joblib.dump(bundle,OUT/'deployment_model.joblib')
 n=score(frame,bundle)
 (OUT/'READY.json').write_text(json.dumps({'symbols':n,'last_date':frame.date.max(),'training_rows':len(g),'training_label_cutoff':g.target_date.max(),'label':summary['label']}))
 print('T+2 ready:',n,'symbols',flush=True)

if __name__=='__main__':
 import sys
 main('--score-only' in sys.argv)
