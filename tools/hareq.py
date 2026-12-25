import json,urllib.request,urllib.error
from haws import HOST, TOK
def req(p,d=None,method=None):
    r=urllib.request.Request("http://"+HOST+p,json.dumps(d).encode() if d is not None else None,{"Authorization":"Bearer "+TOK,"Content-Type":"application/json"},method=method)
    try: return json.loads(urllib.request.urlopen(r,timeout=90).read() or b"{}")
    except urllib.error.HTTPError as e: return {"ERROR":f"{e.code} "+e.read().decode()[:400]}
