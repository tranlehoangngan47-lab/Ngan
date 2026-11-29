"""Run the remaining horizons sequentially to keep memory bounded."""
import subprocess,sys
from pathlib import Path
for key in ('1m','6m','12m'):
 subprocess.run([sys.executable,'-u','optimize_accuracy.py','--horizon',key],check=True)
