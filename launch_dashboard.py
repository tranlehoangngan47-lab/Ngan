"""Start the shared market feed with the server, even before a browser connects."""
import os
from pathlib import Path
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parent


def main():
    os.chdir(ROOT)
    sys.dont_write_bytecode=True
    from realtime_market import shared_feed
    shared_feed(pd.read_csv(ROOT/'data/dnse_inventory/stocks.csv').symbol.tolist())
    from streamlit.web import cli
    sys.argv = ['streamlit','run',str(ROOT/'dashboard_complete.py'),
                '--server.headless=true','--server.address=127.0.0.1','--server.port=8501',
                '--server.fileWatcherType=none','--browser.gatherUsageStats=false']
    sys.exit(cli.main())


if __name__=='__main__':
    main()
