import subprocess,sys
for script in ['download_dnse_market.py','prepare_market.py','long_horizon.py']:
 print('Running',script,flush=True)
 subprocess.run([sys.executable,'-u',script],check=True)
