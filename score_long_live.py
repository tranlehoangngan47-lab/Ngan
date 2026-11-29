from pathlib import Path
import pandas as pd,joblib
from long_horizon import features,HORIZONS,score_latest,BASE
def main():
 f=pd.read_csv('data/dnse_live/prices.csv');parts=[]
 for _,g in f.groupby('symbol',sort=False):parts.append(features(g.tail(180)))
 f=pd.concat(parts,ignore_index=True)
 for label,h in HORIZONS.items():
  b=joblib.load(BASE/label/'model.joblib');out=Path('data/dnse_live')/f'predictions_{label}.csv';n=score_latest(f,b['model'],out,h,b.get('threshold',.5));print(label,n,'symbols',flush=True)
if __name__=='__main__':main()
