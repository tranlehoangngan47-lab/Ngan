"""Local read-only daily data service and WebSocket supervision."""
import subprocess,sys,time,json
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
ROOT=Path('data/dnse_live');ROOT.mkdir(parents=True,exist_ok=True)
def run(script,*args):subprocess.run([sys.executable,script,*args],check=True,stdout=subprocess.DEVNULL)
def main():
 ws=None;retry_after=0
 try:
  while True:
   now=datetime.now(ZoneInfo('Asia/Ho_Chi_Minh'))
   if ws is None or ws.poll() is not None:ws=subprocess.Popen([sys.executable,'live_dnse.py','stream'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
   status=ROOT/'service_status.json';last=json.loads(status.read_text()).get('updated_utc','') if status.exists() else ''
   last_date=datetime.fromisoformat(last).astimezone(ZoneInfo('Asia/Ho_Chi_Minh')).date() if last else None
   # After 18:00 local, reconcile once per weekday. Historical study remains fixed.
   if now.weekday()<5 and now.hour>=18 and last_date!=now.date() and time.monotonic()>=retry_after:
    try:
     run('live_dnse.py','backfill');run('score_live.py');run('score_long_live.py')
     if Path('outputs/expanded/COMPLETE.json').exists():run('refresh_expanded.py')
     status.write_text(json.dumps({'updated_utc':datetime.now(ZoneInfo('UTC')).isoformat()}))
    except Exception as e:
     (ROOT/'service_error.json').write_text(json.dumps({'time':now.isoformat(),'type':type(e).__name__,'retry_seconds':900}))
     retry_after=time.monotonic()+900
   time.sleep(30)
 except KeyboardInterrupt:pass
 finally:
  if ws and ws.poll() is None:ws.terminate();ws.wait(timeout=15)
if __name__=='__main__':main()
