#!/usr/bin/env python3
"""Execute complete auditable cleaning/statistics/chart deliveries from actual case data."""
import argparse,collections,copy,datetime,importlib.metadata,json,math,shutil,sys
from pathlib import Path
import data_tools as dt
from runtime_tools import load,save,sha,file_info

def analyze_complete(rows,config):
    base=dt.analyze(rows,{**config,'inference':[]});report={'input_rows':len(rows),'data_level':config.get('data_level','unspecified'),'units':config.get('units',{}),'observational_unit':config.get('observational_unit','not specified; requires design review'),'descriptive':base['descriptive'],'descriptive_exclusions':base['excluded_per_field'],'tests':[],'status':'completed','limitations':[]}
    requested=copy.deepcopy(config.get('inference',[]))
    for spec in list(requested):
        if spec.pop('pairwise',False) and spec.get('kind')=='group_compare' and len(spec.get('groups',[]))>2:
            import itertools
            for index,(a,b) in enumerate(itertools.combinations(spec['groups'],2),1):requested.append({**spec,'id':spec.get('id','omnibus')+'--pair-'+str(index),'groups':[a,b],'method':'welch','role':'requested_pairwise_contrast'})
    for number,spec in enumerate(requested,1):
        kind=spec['kind'];numeric=[spec['value']] if kind=='group_compare' else [spec['x'],spec['y']] if kind=='correlation' else [*spec.get('predictors',[]),spec.get('target')] if kind=='ols' else []
        required=[*numeric,*([spec['group']] if kind=='group_compare' else [])];kept=[];used=[];exclusions=[]
        for i,row in enumerate(rows,1):
            errors=[]
            if kind=='group_compare' and str(row.get(spec['group'])) not in set(map(str,spec['groups'])):errors.append('Outside requested groups')
            for c in required:
                if c is None or row.get(c) in (None,''):errors.append(str(c)+': missing');continue
                if c in numeric:
                    try:
                        if not math.isfinite(float(row[c])):raise ValueError()
                    except (TypeError,ValueError):errors.append(c+': not finite numeric')
            if errors:exclusions.append({'source_row':i,'reasons':errors})
            else:kept.append(row);used.append(i)
        entry={'test_id':spec.get('id','test-'+str(number)),'specification':spec,'source_rows_used':used,'exclusions':exclusions,'status':'completed'}
        try:
            one=dt.analyze(kept,{**config,'numeric_columns':[],'inference':[spec]})['inference'][0]
            result=one['result'];result.pop('p_holm_across_requested_tests',None);entry['result']=result
            def finite_result(value):
                if isinstance(value,float) and not math.isfinite(value):raise ValueError('Undefined/nonfinite statistical result; report failure rather than a numerical conclusion')
                if isinstance(value,dict):
                    for v in value.values():finite_result(v)
                elif isinstance(value,(list,tuple)):
                    for v in value:finite_result(v)
            finite_result(result)
            if 'pairing' in one:
                entry['pairing']=one['pairing'];keys=one['pairing']['subject_keys'];paired={tuple(x) for x in one['pairing']['aligned_complete_ids']};actual_used=[]
                for source_row,row in zip(used,kept):
                    if tuple(row.get(k) for k in keys) in paired:actual_used.append(source_row)
                    else:entry['exclusions'].append({'source_row':source_row,'reasons':['No aligned complete pair']})
                entry['source_rows_used']=actual_used
            if kind=='group_compare':
                entry['group_descriptive']={str(g):dt.describe([r[spec['value']] for r in kept if str(r[spec['group']])==str(g)]) for g in spec['groups']}
            if kind=='correlation':entry['interpretation_boundary']='Association only; no causal interpretation'
        except (ValueError,KeyError,ZeroDivisionError) as exc:entry.pop('result',None);entry.update(status='unsupported_or_failed',error=str(exc));report['status']='partial'
        report['tests'].append(entry)
    families=collections.defaultdict(list)
    for entry in report['tests']:
        if entry['status']!='completed':continue
        family=entry['specification'].get('family','all_requested_tests');result=entry['result']
        if 'p' in result:families[family].append((entry,None,result['p']))
        if 'pvalues' in result:
            for i,p in enumerate(result['pvalues']):families[family].append((entry,i,p))
    report['multiple_testing']={}
    for family,items in families.items():
        adjusted=dt.holm([x[2] for x in items]);report['multiple_testing'][family]={'method':'Holm','family_size':len(items),'members':[{'test_id':e['test_id'],'term_index':i,'raw_p':p,'adjusted_p':a} for (e,i,p),a in zip(items,adjusted)]}
        for (entry,i,_),adj in zip(items,adjusted):
            if i is None:entry['result']['p_holm']=adj
            else:entry['result'].setdefault('pvalues_holm',[None]*len(entry['result']['pvalues']))[i]=adj
    report['limitations']=['Finite complete cases are selected per specified analysis with original row exclusions recorded. No value imputation.',
      'Normality diagnostics do not prove independence; source design, clustering, experimental units, transformations and scientific interpretation require review.',
      'Holm families are explicitly listed. Include only the prespecified tests/contrasts; exploratory results must be labelled.',
      'Source units are copied from the declared dictionary, not guessed. These computations do not establish a new experimental finding.']
    return report

def _provenance(source,config_path,out,operation):
    out=Path(out);snapshot=out/'source-snapshot';snapshot.mkdir(parents=True,exist_ok=True);shutil.copy2(source,snapshot/Path(source).name)
    save(out/'used-configuration.json',load(config_path));code=out/'executed-code';code.mkdir(exist_ok=True)
    for name in ['runtime_tools.py','data_tools.py','plot_tools.py','research_delivery.py']:
        p=Path(__file__).with_name(name)
        if p.exists():shutil.copy2(p,code/name)
    versions={}
    for package in ['numpy','scipy','matplotlib','statsmodels','openpyxl']:
        try:versions[package]=importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:versions[package]='not installed'
    d={'source':str(source),'source_sha256':sha(source),'configuration_sha256':sha(config_path),'python':sys.version.split()[0],'packages':versions,'operation':operation,'time_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'code_sha256':{p.name:sha(p) for p in code.iterdir()},'reproduce':['python','executed-code/research_delivery.py',operation,'--input','source-snapshot/'+Path(source).name,'--config','used-configuration.json','--out','reproduced']}
    save(out/'reproduce.json',d);return d

def cleaning_delivery(source,config_path,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);cfg=load(config_path);rows=dt.read_table(source,**cfg.get('reader',{}));cleaned,quality=dt.clean(rows,cfg)
    output=out/'cleaned.csv';dt.write_table(output,cleaned,list(cleaned[0]) if cleaned else list(rows[0]) if rows else cfg.get('required_columns',[]));actual=dt.read_table(output)
    if len(actual)!=len(cleaned):raise AssertionError('Saved cleaned CSV row count differs')
    for key,item in quality['fields'].items():
        count=sum(r.get(key) in (None,'') for r in actual)
        if count!=item['missing_after']:raise AssertionError('Saved cleaned CSV missing count differs for '+key)
    quality['source_sha256']=sha(source);quality['cleaned_sha256']=sha(output);quality['actual_output_reopened']=True;save(out/'quality.json',quality)
    change_rows=[{'source_row':e['row'],'column':e['column'],'before':json.dumps(e['before'],ensure_ascii=False),'after':json.dumps(e['after'],ensure_ascii=False),'rule':json.dumps(e['rule'],ensure_ascii=False)} for e in quality['changes']]
    dt.write_table(out/'cell-changes.csv',change_rows,['source_row','column','before','after','rule'])
    issues=collections.Counter(x['kind'] for x in quality['issues']);text=['# Actual cleaning report','',f"Input rows: {quality['input_rows']}; kept: {quality['output_rows']}; removed: {len(quality['removed_rows'])}.",'','|Field|Missing after|Rows after|','|---|---:|---:|']
    text.extend(f"|{k}|{v['missing_after']}|{v['total_after']}|" for k,v in quality['fields'].items());text+=['','Issue counts: '+json.dumps(issues,ensure_ascii=False), '','Raw values, per-cell rules and original-row lineage are in quality.json and cell-changes.csv. Unknown units/censoring remain explicit; no imputation was performed.']
    retained={x['source_row'] for x in quality['row_lineage'] if x['kept']}
    unresolved=[x for x in quality['issues'] if x.get('row') in retained and x['kind'] in {'unknown_unit','unknown_metric','censored','invalid_numeric','out_of_bounds','invalid_date','duplicate_key'}]
    quality['retained_quality_flags']=unresolved;quality['analysis_ready_without_review']=not unresolved
    save(out/'quality.json',quality)
    text+=['','## Review before analysis','',f"Retained rows with unresolved quality flags: {len({x['row'] for x in unresolved})}. Explicit keep-first/keep-last is a rule, not evidence that conflicting measurements are scientifically interchangeable."]
    for x in unresolved:text.append('- '+json.dumps(x,ensure_ascii=False))
    (out/'quality-report.md').write_text('\n'.join(text)+'\n',encoding='utf-8');_provenance(source,config_path,out,'clean');return quality

def statistics_delivery(source,config_path,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);cfg=load(config_path);rows=dt.read_table(source,**cfg.get('reader',{}));report=analyze_complete(rows,cfg);report['source_sha256']=sha(source);save(out/'statistics.json',report)
    text=['# Computed statistical report','',f"Input rows: {len(rows)}. Status: {report['status']}. Observational unit: {report['observational_unit']}.",'','Units: '+json.dumps(report['units'],ensure_ascii=False)]
    text+=['','## Descriptive statistics','','|Field|n|Mean|SD|Median|Q25|Q75|Mean CI|','|---|---:|---:|---:|---:|---:|---:|---|']
    for col,d in report['descriptive'].items():
        text.append('|'+str(col)+'|'+'|'.join(str(d.get(k,'not estimable')) for k in ['n','mean','sd','median','q25','q75','mean_ci'])+'|')
    tidy=[]
    for test in report['tests']:
        text+=['','## '+test['test_id'],'','Specification: '+json.dumps(test['specification'],ensure_ascii=False),f"Used original rows: {test['source_rows_used']}; excluded: {json.dumps(test['exclusions'],ensure_ascii=False)}.",'','```json',json.dumps(test.get('result',{'error':test.get('error')}),ensure_ascii=False,indent=2),'```']
        r=test.get('result',{});tidy.append({'test_id':test['test_id'],'status':test['status'],'method':r.get('method'),'estimate':r.get('mean_difference',r.get('r')),'ci':json.dumps(r.get('ci'),ensure_ascii=False),'p':r.get('p'),'p_holm':r.get('p_holm'),'used_rows':len(test['source_rows_used']),'error':test.get('error','')})
        if 'mean_difference' in r:
            a,b=test['specification']['groups'];text+=['',f"Estimated {a} minus {b}: {r['mean_difference']}; confidence interval {r.get('ci')}; raw p={r.get('p')}, Holm-adjusted p={r.get('p_holm')}. This is an estimate of the specified contrast; a large p-value does not establish equivalence or absence of an effect."]
    dt.write_table(out/'test-summary.csv',tidy,['test_id','status','method','estimate','ci','p','p_holm','used_rows','error'])
    text+=['','## Interpretation boundary','',*report['limitations']];(out/'statistics-report.md').write_text('\n'.join(text)+'\n',encoding='utf-8')
    _provenance(source,config_path,out,'statistics');return report

def chart_delivery(source,config_path,out):
    from plot_tools import draw
    out=Path(out);out.mkdir(parents=True,exist_ok=True);results=[]
    report={'source_sha256':sha(source),'configuration_sha256':sha(config_path),'status':'running','charts':results,'all_generated':False,'limitations':['Only files in this run manifest belong to the current delivery; pre-existing unlisted files may be stale. Chart meaning and actual previews require scientific/visual review.']};save(out/'chart-index.json',report)
    try:
        cfg=load(config_path);_provenance(source,config_path,out,'charts');rows=dt.read_table(source,**cfg.get('reader',{}));charts=cfg.get('charts') or [cfg];names=[c.get('name','figure') for c in charts]
        if len(set(names))!=len(names):raise ValueError('Chart output names must be distinct')
        for chart in charts:
            record=draw(rows,chart,out);record['source_sha256']=sha(source);results.append(record);save(out/'chart-index.json',report)
        report.update(input_rows=len(rows),status='completed',all_generated=len(results)==len(charts));save(out/'chart-index.json',report)
    except Exception as exc:
        report.update(status='failed',error=str(exc),all_generated=False);save(out/'chart-index.json',report);raise
    text=['# Actual figure index','']
    for chart in results:text+=['## '+chart['spec'].get('name','figure'),'',chart['caption'],'',f"Included {chart['included_rows']} rows; excluded original rows {chart['excluded_source_rows']}.",'',*['- '+Path(f['path']).name for f in chart['files']],'']
    (out/'figure-report.md').write_text('\n'.join(text),encoding='utf-8');return report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('operation',choices=['clean','statistics','charts']);p.add_argument('--input',required=True);p.add_argument('--config',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    f={'clean':cleaning_delivery,'statistics':statistics_delivery,'charts':chart_delivery}[a.operation];r=f(a.input,a.config,a.out);print(json.dumps({'operation':a.operation,'status':r.get('status','completed'),'out':a.out},ensure_ascii=False))
    if r.get('status')=='partial':raise SystemExit(2)
if __name__=='__main__':main()
