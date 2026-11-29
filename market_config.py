from pathlib import Path
import sys
sys.path.insert(0,str(Path('.dnse_deps').resolve()))
def credentials():
    import os
    cfg={}
    p=Path('.env.dnse')
    if p.exists():
        cfg=dict(l.strip().split('=',1) for l in p.read_text().splitlines() if l.strip() and not l.startswith('#'))
    return {k:os.environ.get(k,cfg.get(k,'')) for k in ['DNSE_API_KEY','DNSE_API_SECRET']}
def client():
    from dnse import DNSEClient
    cfg=credentials()
    if not all(cfg.values()):raise RuntimeError('Missing local DNSE configuration')
    return DNSEClient(api_key=cfg['DNSE_API_KEY'],api_secret=cfg['DNSE_API_SECRET'],base_url='https://openapi.dnse.com.vn')
