import subprocess,sys
for args in [['download_all_history.py','--refresh'],['audit_alltime.py'],['normalize_alltime.py'],['score_expanded.py']]:
 subprocess.run([sys.executable,'-u',*args],check=True)
subprocess.run([sys.executable,'archive_forecasts.py'],check=True)
subprocess.run([sys.executable,'collect_foreign_daily.py'],check=True)
subprocess.run([sys.executable,'additional_features.py'],check=True)
