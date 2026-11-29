"""Run historical evaluation using all retained price history and richer features."""
from pathlib import Path
import expanded_features as ef
import long_horizon as lh
lh.BASE=Path('outputs/expanded');lh.BASE.mkdir(parents=True,exist_ok=True);lh.FEATURES=ef.FEATURES
def prepare():
 f=ef.build();f.to_pickle(lh.BASE/'features.pkl');return f
lh.prepare=prepare
if __name__=='__main__':lh.main()
