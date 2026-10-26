import subprocess,pathlib,json
root=pathlib.Path.cwd();ev=root/'docs/r2-verification/evidence/R6'
commands=[['cmake','-S','.','-B','build-r2-verify','-G','Ninja','-DCMAKE_BUILD_TYPE=Debug','-DGOOSE_BUILTIN_LIBS=','-DCMAKE_CXX_FLAGS_DEBUG=-O0 -g0','-DCMAKE_C_FLAGS_DEBUG=-O0 -g0'],['cmake','--build','build-r2-verify','-j','1']]
records=[]
for name,command in zip(['configure','build'],commands):
 with (ev/(name+'.stdout')).open('w') as stdout,(ev/(name+'.stderr')).open('w') as stderr:
  p=subprocess.run(command,stdout=stdout,stderr=stderr)
 record={'command':command,'cwd':str(root),'exit_status':p.returncode,'stdout':str((ev/(name+'.stdout')).relative_to(root)),'stderr':str((ev/(name+'.stderr')).relative_to(root))}
 records.append(record);(ev/'build-status.json').write_text(json.dumps(records,indent=2)+'\n')
 print(name+' exit '+str(p.returncode),flush=True)
 if p.returncode:break
