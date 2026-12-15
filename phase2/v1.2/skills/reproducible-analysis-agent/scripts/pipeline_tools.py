#!/usr/bin/env python3
"""Run a reviewed task-specific analysis DAG with content-addressed checkpoints."""
import argparse,datetime,hashlib,json,os,subprocess,sys,time
from pathlib import Path
from runtime_tools import load,save,sha

def run(plan,workdir):
    work=Path(workdir).resolve();work.mkdir(parents=True,exist_ok=True);state_path=work/'pipeline-state.json'
    previous=load(state_path) if state_path.exists() else {'stages':{}};stages=plan['stages'];names=[x['id'] for x in stages]
    if len(set(names))!=len(names):raise ValueError('Duplicate stage IDs')
    stages={x['id']:x for x in stages};ordered=[];visiting=set();visited=set()
    def visit(key):
        if key not in stages:raise ValueError('Unknown dependency '+key)
        if key in visiting:raise ValueError('Cyclic pipeline')
        if key in visited:return
        visiting.add(key)
        for parent in stages[key].get('depends_on',[]):visit(parent)
        visiting.remove(key);visited.add(key);ordered.append(key)
    for key in names:visit(key)
    state={'started_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'plan':plan,'stages':{},'status':'running'}
    def path(value):return Path(value).resolve() if Path(value).is_absolute() else (work/value).resolve()
    for key in ordered:
        stage=stages[key];command=[sys.executable if x=='$PYTHON' else str(x) for x in stage['command']]
        inputs=[path(x) for x in stage.get('inputs',[])];outputs=[path(x) for x in stage.get('outputs',[])]
        try:
            if any(not p.is_file() for p in inputs):raise ValueError('Missing declared input')
            dependencies={k:{'signature':state['stages'][k].get('signature'),'outputs':state['stages'][k].get('output_sha256',{})} for k in stage.get('depends_on',[])}
            code_files=[path(x) for x in stage.get('code_files',[])]
            code_files+= [path(x) for x in command if str(x).lower().endswith(('.py','.sh','.js')) and path(x).is_file()]
            if any(not p.is_file() for p in code_files):raise ValueError('Missing declared executable/imported code file')
            code_hashes={str(p):sha(p) for p in code_files}
            signature=hashlib.sha256(json.dumps({'command':command,'inputs':{str(p):sha(p) for p in inputs},'dependencies':dependencies,'code':code_hashes,'environment':stage.get('environment',{})},sort_keys=True).encode()).hexdigest()
            old=previous.get('stages',{}).get(key,{})
            if outputs and old.get('signature')==signature and old.get('status')=='completed' and all(p.is_file() and p.stat().st_size and old.get('output_sha256',{}).get(str(p))==sha(p) for p in outputs):
                state['stages'][key]={**old,'cache_hit':True};save(state_path,state);continue
            old_outputs={str(p):(p.stat().st_mtime_ns,p.stat().st_size,sha(p)) for p in outputs if p.is_file()}
            env=os.environ.copy();env.update({str(k):str(v) for k,v in stage.get('environment',{}).items()});start=time.monotonic()
            result=subprocess.run(command,cwd=work,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=stage.get('timeout_seconds',120))
            stdout=work/(key+'-stdout.log');stderr=work/(key+'-stderr.log');stdout.write_text(result.stdout,encoding='utf-8');stderr.write_text(result.stderr,encoding='utf-8')
            entry={'signature':signature,'status':'completed' if result.returncode==0 else 'failed','cache_hit':False,'return_code':result.returncode,'elapsed_seconds':time.monotonic()-start,
              'stdout':str(stdout),'stderr':str(stderr),'input_sha256':{str(p):sha(p) for p in inputs},'output_sha256':{str(p):sha(p) for p in outputs if p.is_file()}}
            if result.returncode==0 and any(not p.is_file() or not p.stat().st_size for p in outputs):entry.update(status='failed',error='Command exited 0 but a declared output is missing or empty')
            stale=[str(p) for p in outputs if p.is_file() and old_outputs.get(str(p))==(p.stat().st_mtime_ns,p.stat().st_size,sha(p))]
            if result.returncode==0 and stale:entry.update(status='failed',error='A cache-miss run did not regenerate declared outputs',stale_outputs=stale)
            entry['dependency_evidence']=dependencies;entry['code_sha256']=code_hashes
            state['stages'][key]=entry;save(state_path,state)
            if entry['status']=='failed':state['status']='failed';state['failed_stage']=key;break
        except Exception as exc:
            state['stages'][key]={'status':'failed','error':str(exc),'exception_type':type(exc).__name__};state['status']='failed';state['failed_stage']=key;break
    else:state['status']='completed'
    state['finished_at']=datetime.datetime.now(datetime.timezone.utc).isoformat();save(state_path,state);return state

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--plan',required=True);p.add_argument('--workdir',required=True);a=p.parse_args();r=run(load(a.plan),a.workdir)
    print(json.dumps({'status':r['status'],'stages':{k:v['status'] for k,v in r['stages'].items()}}));raise SystemExit(0 if r['status']=='completed' else 1)
if __name__=='__main__':main()
