import subprocess,sys
for script in ['audit_alltime.py','normalize_alltime.py','train_expanded.py','evaluate_expanded.py','deploy_expanded.py','settlement_forecast.py','archive_forecasts.py']:
 print('Running',script,flush=True);subprocess.run([sys.executable,'-u',script],check=True)
