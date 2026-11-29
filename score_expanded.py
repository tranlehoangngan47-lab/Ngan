from pathlib import Path
import json,joblib
import expanded_features as ef
import long_horizon as lh
def main():
 root=Path('outputs/expanded');f=ef.build();lh.FEATURES=ef.FEATURES;rows=[]
 for key,h in lh.HORIZONS.items():
  out=root/key;b=joblib.load(out/'deployment_model.joblib');n=lh.score_latest(f,b['model'],out/'deployment_predictions.csv',h,b.get('threshold',.5));rows.append({'horizon':key,'prediction_date':f.date.max(),'predicted_symbols':n,'training_label_cutoff':b['training_label_cutoff'],'feature_count':len(ef.FEATURES)})
 if (root/'t2/READY.json').exists():
  from settlement_forecast import score
  score(f,joblib.load(root/'t2/deployment_model.joblib'))
 (root/'runtime_status.json').write_text(json.dumps(rows,indent=2),encoding='utf-8');print('Expanded daily predictions updated',flush=True)
if __name__=='__main__':main()
