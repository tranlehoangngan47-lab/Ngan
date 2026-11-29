"""Research-only CatBoost temporal ablation for T+2."""
import os,sys,json,time
os.environ.setdefault('OMP_NUM_THREADS','8')
sys.path.insert(0,str(__import__('pathlib').Path('.model_deps').resolve()))
import joblib,numpy as np,pandas as pd
from catboost import CatBoostClassifier
from sklearn.metrics import accuracy_score,balanced_accuracy_score,roc_auc_score
from expanded_features import FEATURES
OUT=__import__('pathlib').Path('outputs/catboost_experiment');OUT.mkdir(parents=True,exist_ok=True)

def main():
    frame=pd.read_pickle('outputs/expanded/features.pkl').sort_values(['date','symbol'])
    dates=sorted(frame.date.unique());entry=dict(zip(dates[:-1],dates[1:]));target=dict(zip(dates[:-3],dates[3:]))
    e=frame[['symbol','date','open','quality_ok']].rename(columns={'date':'entry_date','open':'entry_open','quality_ok':'entry_quality'})
    x=frame[['symbol','date','close','quality_ok','eligible']+FEATURES].copy();x['entry_date']=x.date.map(entry);x['target_date']=x.date.map(target)
    x=x.merge(e,on=['symbol','entry_date'],how='left',validate='many_to_one')
    out=frame[['symbol','date','close','quality_ok']].rename(columns={'date':'target_date','close':'target_close','quality_ok':'target_quality'})
    x=x.merge(out,on=['symbol','target_date'],how='left',validate='many_to_one')
    x=x[x.eligible&x.entry_quality.eq(True)&x.target_quality.eq(True)&x.entry_open.gt(0)&x.target_close.gt(0)&x.entry_open.ne(x.target_close)&x[FEATURES].notna().all(axis=1)].copy();x['y']=x.target_close.gt(x.entry_open).astype(int)
    train=x[x.target_date<'2025-01-01'];test=x[(x.date>='2025-01-01')&(x.target_date<='2026-06-30')]
    configs={'all_history':train,'recent_3y':train[train.date>='2022-01-01']}
    records=[]
    for name,tr in configs.items():
        sample=tr.sample(min(100000,len(tr)),random_state=42).sort_values(['date','symbol'])
        model=CatBoostClassifier(iterations=120,depth=6,learning_rate=.08,l2_leaf_reg=12,loss_function='Logloss',eval_metric='AUC',random_seed=42,verbose=False,thread_count=8,allow_writing_files=False,has_time=True)
        t=time.time();model.fit(sample[FEATURES],sample.y)
        p=model.predict_proba(test[FEATURES])[:,1];pred=p>=.5
        records.append({'model':name,'train_rows':len(sample),'test_rows':len(test),'accuracy':accuracy_score(test.y,pred),'balanced_accuracy':balanced_accuracy_score(test.y,pred),'auc':roc_auc_score(test.y,p),'train_seconds':round(time.time()-t)})
        model.save_model(str(OUT/f'{name}.cbm'))
    pd.DataFrame(records).to_csv(OUT/'metrics.csv',index=False)
    summary={'label':'Next-session open to T+2 close','train_label_cutoff':'2024-12-31','test_feature_start':test.date.min(),'test_target_end':test.target_date.max(),'features':len(FEATURES),'configs':records,'selection':'No deployment selection; fixed parameters; 100k reproducible sample per configuration','deployment_changed':False,'target_accuracy':.85}
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary),flush=True)
if __name__=='__main__':main()
