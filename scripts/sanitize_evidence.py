"""Remove opaque provider state and local paths from saved evaluation evidence."""
from pathlib import Path

def sanitize(value):
    if isinstance(value,dict):
        return {sanitize(k):sanitize(v) for k,v in value.items() if k not in ('thoughtSignature','signature','authorization','access_token','refresh_token')}
    if isinstance(value,list):
        return [sanitize(v) for v in value if not (isinstance(v,dict) and v.get('thought') is True)]
    if isinstance(value,str):
        root=str(Path.cwd().resolve())
        for prefix in (root,root.replace('\\','/')):
            value=value.replace(prefix+'\\','').replace(prefix+'/','')
        return value
    return value
