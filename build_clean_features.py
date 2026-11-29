import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0,str(Path('.model_deps').resolve()))
from expanded_features import build
ROOT=Path('data/dnse_alltime/normalized');out=ROOT/'prices_for_features.csv';f=pd.read_csv(ROOT/'prices_daily_clean.csv');f['quality_ok']=f.quality_ok_strict;f.drop(columns=['quality_ok_strict']).to_csv(out,index=False)
features=build(out);features.to_pickle(ROOT/'features_clean.pkl');print('features',len(features),'eligible',int(features.eligible.sum()))
