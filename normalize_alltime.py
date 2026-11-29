from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import prepare_market as p
p.root=Path('data/dnse_alltime');p.DATE_START='1970-01-01';p.DATE_END=datetime.now(ZoneInfo('Asia/Ho_Chi_Minh')).strftime('%Y-%m-%d');p.main()
