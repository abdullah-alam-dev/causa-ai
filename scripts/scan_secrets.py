"""Local/CI secret scan. Reports locations and rule names, never matched values."""
import argparse,json,os,re,subprocess,sys
from pathlib import Path

RULES={
 'google-api-key':r'AIza[0-9A-Za-z_-]{30,}',
 'github-token':r'(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})',
 'private-key':r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
 'aws-access-key':r'AKIA[0-9A-Z]{16}',
 'openai-token':r'sk-(?:proj-)?[A-Za-z0-9_-]{32,}',
 'slack-token':r'xox[baprs]-[A-Za-z0-9-]{20,}',
 'credential-url':r'https?://[^\s/@:]+:[^\s/@]+@',
 'secret-assignment':r'''(?i)(?:api_key|access_token|client_secret|password)\s*[=:]\s*["']([A-Za-z0-9_./+-]{24,})["']''',
}

def git(*args):return subprocess.check_output(['git',*args])
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--history',action='store_true');args=parser.parse_args()
 patterns={k:re.compile(v) for k,v in RULES.items()};known=[]
 # Compare configured local secrets without ever printing their values.
 try:
  from dotenv import dotenv_values
  known=[v for k,v in dotenv_values('.env').items() if v and len(v)>=12 and any(t in k.upper() for t in ('KEY','TOKEN','SECRET','PASSWORD'))]
 except ImportError:pass
 findings=[];checked=0
 def scan(label,data):
  nonlocal checked
  if b'\0' in data[:8000]:return
  checked+=1;text=data.decode('utf-8',errors='replace')
  for n,line in enumerate(text.splitlines(),1):
   for rule,pattern in patterns.items():
    if pattern.search(line):findings.append(dict(location=label,line=n,rule=rule))
   if any(v in line for v in known):findings.append(dict(location=label,line=n,rule='configured-local-secret'))
 paths=git('ls-files','--cached','--others','--exclude-standard','-z').decode().split('\0')
 for name in sorted(set(filter(None,paths))):
  p=Path(name)
  if p.is_file():scan(name,p.read_bytes())
 commits=git('rev-list','--all').decode().splitlines() if args.history else []
 seen=set()
 for commit in commits:
  for entry in git('ls-tree','-r','-z',commit).split(b'\0'):
   if not entry:continue
   meta,name=entry.split(b'\t',1);_,kind,oid=meta.split()
   if kind!=b'blob' or oid in seen:continue
   seen.add(oid);scan(commit[:12]+':'+name.decode(),git('cat-file','blob',oid.decode()))
 print(json.dumps(dict(files_and_blobs_scanned=checked,commits_scanned=len(commits),findings=findings),indent=2))
 return 1 if findings else 0
if __name__=='__main__':sys.exit(main())
