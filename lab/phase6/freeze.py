import hashlib,json,sys
from pathlib import Path
out=Path(__file__).resolve().parent
paths={'before':Path(sys.argv[1]),'after':out.parents[1]}
versions={}
for name,base in paths.items():
    versions[name]={str(p.relative_to(base)):hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in sorted((base/'backend').rglob('*')) if p.suffix in {'.py','.pt','.json'}}
with (out/'freeze.json').open('x') as f:
    json.dump(versions,f,indent=2)
