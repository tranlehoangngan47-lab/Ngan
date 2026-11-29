"""Save immutable snapshots, recording actual availability rather than backdating."""
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parent/'outputs/expanded'

def archive(root=ROOT):
 saved=[]
 keys=['1w','1m','6m','12m']
 if (root/'t2/READY.json').exists():keys.append('t2')
 for key in keys:
  folder=root/key;data=(folder/'deployment_predictions.csv').read_bytes()
  model_hash=hashlib.sha256((folder/'deployment_model.joblib').read_bytes()).hexdigest()
  digest=hashlib.sha256(data+model_hash.encode()).hexdigest()
  destination=root/'forecast_archive'/key/digest
  if destination.exists():continue
  destination.mkdir(parents=True)
  (destination/'predictions.csv').write_bytes(data)
  (destination/'manifest.json').write_text(json.dumps({'recorded_at_utc':datetime.now(timezone.utc).isoformat(),'horizon':key,'model_sha256':model_hash,'predictions_sha256':hashlib.sha256(data).hexdigest(),'availability_rule':'Available no earlier than recorded_at_utc. Historical snapshots are not prospective evidence.'},indent=2),encoding='utf-8')
  saved.append(key)
 return saved

if __name__=='__main__':print('Archived new forecast snapshots:',archive())
