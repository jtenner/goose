"""Run one item only. Any failed phase leaves all evidence and scratch in place."""
from pathlib import Path
import subprocess
import sys
import datetime
import json

ROOT=Path(__file__).resolve().parent
item=sys.argv[1]
record=ROOT/item
phases=[] if '--skip-build' in sys.argv else [('build-pair',['build_pair.py',item])]
phases += [('qualification',['lane.py','qualify',item]),('measurement',['lane.py','measure',item]),('close',['close_item.py',item])]
for name,args in phases:
    argv=[sys.executable,str(ROOT/args[0]),*args[1:]]
    print(item,name,'START',datetime.datetime.now(datetime.timezone.utc).isoformat(),flush=True)
    with (record/(name+'.stdout')).open('wb') as out,(record/(name+'.stderr')).open('wb') as err:
        p=subprocess.run(argv,stdout=out,stderr=err)
    (record/(name+'.exit')).write_text(str(p.returncode)+'\n')
    if name!='close':
        (record/(name+'-command.json')).write_text(json.dumps({'argv':argv,'exit_status':p.returncode,'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()},indent=2)+'\n')
    print(item,name,'EXIT',p.returncode,flush=True)
    if p.returncode:
        stop=record/'stop-measure.json'
        if name=='measurement' and stop.exists() and 'Too few stable' in json.loads(stop.read_text())['cause']:
            print(item,'CONTROL NOISE: park unproven, no ranked estimate',flush=True)
            phases[-1]=('close',['close_noise.py',item])
            continue
        print((record/(name+'.stderr')).read_text()[-4500:],flush=True)
        raise SystemExit(p.returncode)
    if name=='close':
        print((record/(name+'.stdout')).read_text(),flush=True)
