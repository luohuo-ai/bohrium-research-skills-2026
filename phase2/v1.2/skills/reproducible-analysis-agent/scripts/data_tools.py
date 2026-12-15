#!/usr/bin/env python3
"""Auditable rule-based cleaning, read-only SQLite, and design-explicit statistics."""
import argparse,contextlib,csv,datetime,decimal,io,itertools,json,math,re,sqlite3,unicodedata
from pathlib import Path
from runtime_tools import load,save,sha
D=decimal.Decimal

def read_table(path,encoding='utf-8-sig',delimiter=None,sheet=None,query=None,parameters=()):
    path=Path(path);ext=path.suffix.lower()
    if ext in {'.sqlite','.db','.sqlite3'}:
        if not query:raise ValueError('SQLite requires an explicit task-grounded read-only SELECT query')
        with contextlib.closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)) as conn:
            conn.execute('PRAGMA query_only=ON');conn.row_factory=sqlite3.Row
            return [dict(x) for x in conn.execute(query,parameters).fetchall()]
    if ext=='.json':
        d=load(path)
        if not isinstance(d,list) or any(not isinstance(x,dict) for x in d):raise ValueError('Expected JSON array of records; adapt actual case explicitly')
        return d
    if ext=='.xlsx':
        import openpyxl
        book=openpyxl.load_workbook(path,read_only=True,data_only=True);ws=book[sheet] if sheet else book.active
        items=iter(ws.values);head=list(next(items,[]))
        if not head or any(x is None or str(x).strip()=='' for x in head) or len(set(head))!=len(head):
            book.close();raise ValueError('Missing or duplicate Excel header; resolve source field mapping explicitly')
        rows=[dict(zip(head,x)) for x in items];book.close();return rows
    text=path.read_text(encoding=encoding)
    if delimiter is None:
        delimiter='\t' if ext=='.tsv' else ','
    reader=csv.DictReader(io.StringIO(text),delimiter=delimiter)
    if reader.fieldnames is None:raise ValueError('Missing header')
    if len(set(reader.fieldnames))!=len(reader.fieldnames):raise ValueError('Duplicate column names; resolve dictionary mapping explicitly')
    rows=list(reader)
    if any(None in x for x in rows):raise ValueError('Rows have more fields than header; check separator/quoting')
    return rows

def write_table(path,rows,columns=None):
    cols=list(columns or dict.fromkeys(k for x in rows for k in x));path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=cols);w.writeheader();w.writerows(rows)

def normalize_number(raw,rule):
    text=unicodedata.normalize('NFKC',str(raw)).strip().replace('−','-')
    if rule.get('thousands_separator'):text=text.replace(rule['thousands_separator'],'')
    if rule.get('decimal_separator')==',':text=text.replace(',','.')
    # Unit suffix stripping is only enabled by an explicit dictionary mapping.
    unit=rule.get('source_unit')
    if unit and text.endswith(unit):text=text[:-len(unit)].strip()
    if not re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?',text):raise ValueError('Ambiguous or nonnumeric value')
    with decimal.localcontext() as ctx:
        ctx.prec=max(40,len(text)+20)
        value=D(text)
        if not value.is_finite():raise ValueError('Non-finite value')
        value=value*D(str(rule.get('factor','1')))+D(str(rule.get('offset','0')))
        return value

def clean(rows,rules):
    rows=[dict(x) for x in rows];columns=rules.get('columns',{});out=[];events=[];issues=[]
    expected=rules.get('required_columns',[])
    if any(any(k not in row for k in expected) for row in rows):raise ValueError('Missing dictionary-required columns in one or more rows')
    seen={};keys=rules.get('deduplicate',{}).get('keys',[]);action=rules.get('deduplicate',{}).get('action','flag')
    if action not in {'flag','keep_first','keep_last'}:raise ValueError('Unknown deduplication action')
    if keys and any(any(k not in row or row[k] is None or str(row[k]).strip()=='' for k in keys) for row in rows):
        raise ValueError('Deduplication key missing; cannot merge unidentified records')
    for i,source in enumerate(rows,1):
        row=dict(source);keep=True
        for col,base in columns.items():
            if col not in row:issues.append({'row':i,'column':col,'kind':'absent_column'});continue
            rule=dict(base)
            if 'by_metric' in base:
                metric=source.get(base.get('metric_column','metric'))
                if metric not in base['by_metric']:
                    issues.append({'row':i,'column':col,'kind':'unknown_metric','value':metric});continue
                rule.update(base['by_metric'][metric])
            before=row[col];raw='' if before is None else str(before)
            tokens=[str(x) for x in rule.get('missing_tokens',[''])]
            if before is None or raw.strip() in tokens:
                row[col]=None;issues.append({'row':i,'column':col,'kind':'missing','original':before})
            elif rule.get('type') in {'number','integer'}:
                if re.match(r'^\s*[<>≤≥]',raw):
                    issues.append({'row':i,'column':col,'kind':'censored','original':before});continue
                unit_column=rule.get('unit_column');source_unit=source.get(unit_column) if unit_column else None
                if unit_column:
                    if not rule.get('target_unit'):raise ValueError('A declared unit_column needs explicit target_unit')
                    conversions=rule.get('unit_conversions',{})
                    if source_unit not in conversions:
                        issues.append({'row':i,'column':col,'kind':'unknown_unit','unit_column':unit_column,'original_unit':source_unit});continue
                    conversion=conversions[source_unit]
                    if not isinstance(conversion,dict):raise ValueError('Each unit conversion must declare factor/offset explicitly')
                    rule.update(conversion);rule['source_unit']=str(source_unit)
                try:
                    value=normalize_number(before,rule)
                    if rule['type']=='integer' and value!=value.to_integral_value():raise ValueError('Noninteger value in integer field')
                    row[col]=str(value)
                    if unit_column and row.get(unit_column)!=rule['target_unit']:
                        events.append({'row':i,'column':unit_column,'before':row.get(unit_column),'after':rule['target_unit'],'rule':{'converted_value_column':col,'source_unit':source_unit,'target_unit':rule['target_unit'],'factor':str(rule.get('factor','1')),'offset':str(rule.get('offset','0'))}})
                        row[unit_column]=rule['target_unit']
                    lo=rule.get('min');hi=rule.get('max')
                    if (lo is not None and value<D(str(lo))) or (hi is not None and value>D(str(hi))):
                        issues.append({'row':i,'column':col,'kind':'out_of_bounds','original':before,'converted':str(value)})
                        if rule.get('invalid_action','flag')=='null':row[col]=None
                except (ValueError,decimal.InvalidOperation):
                    issues.append({'row':i,'column':col,'kind':'invalid_numeric','original':before})
                    if rule.get('invalid_action','flag')=='null':row[col]=None
            elif rule.get('type')=='date':
                try:row[col]=datetime.datetime.strptime(raw,rule['format']).isoformat()
                except (ValueError,KeyError):issues.append({'row':i,'column':col,'kind':'invalid_date','original':before})
            else:
                text=raw.strip() if rule.get('strip') else raw
                if rule.get('casefold'):text=text.casefold()
                if rule.get('mapping'):text=rule['mapping'].get(text,text)
                row[col]=text
            if before!=row[col]:events.append({'row':i,'column':col,'before':before,'after':row[col],'rule':rule})
        if keys:
            if any(row.get(k) is None or str(row[k]).strip()=='' for k in keys):raise ValueError('Normalized deduplication key missing; do not merge records with unknown identity')
            key=tuple(str(row[k]) for k in keys)
            if key in seen:
                j=seen[key];different=[k for k in set(row)|set(out[j]['data']) if row.get(k)!=out[j]['data'].get(k)]
                issues.append({'row':i,'kind':'duplicate_key','first_row':out[j]['source_row'],'key':list(key),'conflicting_columns':sorted(different),'resolution':action})
                if action=='keep_first':keep=False
                elif action=='keep_last':out[j]['kept']=False;seen[key]=len(out)
            else:seen[key]=len(out)
        out.append({'source_row':i,'kept':keep,'data':row})
    kept=[x['data'] for x in out if x['kept']]
    report={'input_rows':len(rows),'output_rows':len(kept),'removed_rows':[x['source_row'] for x in out if not x['kept']],
      'fields':{k:{'missing_after':sum(x.get(k) is None or x.get(k)=='' for x in kept),'total_after':len(kept)} for k in dict.fromkeys(k for row in rows for k in row)},
      'issues':issues,'changes':events,'row_lineage':out,'imputation_performed':False,
      'limitations':['No statistical outlier removal, value imputation, or recovery of unavailable source values. Explicit rules only.']}
    assert report['output_rows']+len(report['removed_rows'])==report['input_rows']
    return kept,report

def finite(values):
    import numpy as np
    a=np.asarray(values,dtype=float)
    if a.ndim!=1 or not np.isfinite(a).all():raise ValueError('Statistics require explicit finite numeric observations; handle missing/censoring first')
    return a

def describe(values,confidence=.95):
    import numpy as np
    from scipy import stats
    if not 0<float(confidence)<1:raise ValueError('Confidence level must be between 0 and 1')
    a=finite(values);n=len(a)
    if not n:raise ValueError('Empty sample')
    mean=float(a.mean());sd=float(a.std(ddof=1)) if n>1 else None
    ci=None if n<2 else [float(x) for x in stats.t.interval(confidence,n-1,loc=mean,scale=sd/math.sqrt(n))] if sd else [mean,mean]
    normal=float(stats.shapiro(a).pvalue) if 3<=n<=5000 and np.ptp(a)>0 else None
    return {'n':n,'mean':mean,'sd':sd,'median':float(np.median(a)),'q25':float(np.quantile(a,.25)),'q75':float(np.quantile(a,.75)),
      'min':float(a.min()),'max':float(a.max()),'mean_ci':ci,'confidence_level':confidence,'shapiro_p':normal,'shapiro_note':'Diagnostic only; sampling design and estimand determine inference. Null means inapplicable.'}

def holm(pvalues):
    if any(not 0<=float(p)<=1 for p in pvalues):raise ValueError('p values must be in [0,1]')
    order=sorted(range(len(pvalues)),key=lambda i:pvalues[i]);out=[0.]*len(order);last=0.
    for rank,i in enumerate(order):last=max(last,min(1.,(len(order)-rank)*float(pvalues[i])));out[i]=last
    return out

def compare(a,b,method='welch',confidence=.95):
    import numpy as np
    from scipy import stats
    if not 0<float(confidence)<1:raise ValueError('Confidence level must be between 0 and 1')
    a=finite(a);b=finite(b)
    if min(len(a),len(b))<2:raise ValueError('At least two independent observations per group (or two pairs) required')
    if method=='paired':
        if len(a)!=len(b):raise ValueError('Paired samples must be aligned by explicit subject key')
        delta=a-b
        if delta.std(ddof=1)==0:raise ValueError('Constant paired difference: inferential t statistic undefined')
        t=stats.ttest_rel(a,b);ci=t.confidence_interval(confidence)
        return {'method':'paired_t','n_pairs':len(a),'mean_difference':float(delta.mean()),'cohen_dz':float(delta.mean()/delta.std(ddof=1)),
          't':float(t.statistic),'df':float(t.df),'p':float(t.pvalue),'ci':[float(ci.low),float(ci.high)],'confidence_level':confidence}
    if method=='mannwhitney':
        t=stats.mannwhitneyu(a,b,alternative='two-sided',method='auto');effect=2*float(t.statistic)/(len(a)*len(b))-1
        rng=np.random.default_rng(2026);effects=[]
        for _ in range(1000):
            aa=rng.choice(a,len(a),replace=True);bb=rng.choice(b,len(b),replace=True)
            effects.append(2*float(stats.mannwhitneyu(aa,bb,method='asymptotic').statistic)/(len(a)*len(b))-1)
        alpha=(1-confidence)/2
        return {'method':'mann_whitney','u':float(t.statistic),'p':float(t.pvalue),'rank_biserial_a_over_b':effect,
          'effect_ci':[float(x) for x in np.quantile(effects,[alpha,1-alpha])],'ci_method':'percentile bootstrap 1000 independent resamples, seed=2026',
          'interpretation':'Distribution/rank difference; median shift requires comparable distribution shapes.'}
    if method!='welch':raise ValueError('Method must be explicit welch, paired, or mannwhitney')
    va=float(a.var(ddof=1));vb=float(b.var(ddof=1))
    if va==0 and vb==0:raise ValueError('Both groups have zero variance; inferential test undefined')
    t=stats.ttest_ind(a,b,equal_var=False);ci=t.confidence_interval(confidence)
    pooled=math.sqrt(((len(a)-1)*va+(len(b)-1)*vb)/(len(a)+len(b)-2));dfp=len(a)+len(b)-2
    g=(1-3/(4*dfp-1))*float(a.mean()-b.mean())/pooled
    levene=float(stats.levene(a,b,center='median').pvalue) if va and vb else None
    return {'method':'welch_t','n_a':len(a),'n_b':len(b),'mean_difference':float(a.mean()-b.mean()),'hedges_g_pooled_sd':g,
      't':float(t.statistic),'df':float(t.df),'p':float(t.pvalue),'ci':[float(ci.low),float(ci.high)],'confidence_level':confidence,'levene_median_p':levene,
      'limitations':['Independent observations and sampling design must be justified; Welch does not correct clustering or pseudo-replication.']}

def analyze(rows,config):
    import numpy as np
    from scipy import stats
    if config.get('data_level')=='published_aggregate' and config.get('inference'):
        raise ValueError('Published table cells are not experimental replicates: requested population inference refused')
    targets=config.get('numeric_columns',[]);result={'data_level':config.get('data_level','unspecified'),'descriptive':{},'inference':[],
      'warnings':[],'input_rows':len(rows),'excluded_per_field':{}}
    for c in targets:
        vals=[];excluded=[]
        for i,row in enumerate(rows,1):
            try:v=float(row[c]);assert math.isfinite(v);vals.append(v)
            except (ValueError,TypeError,KeyError,AssertionError):excluded.append(i)
        result['excluded_per_field'][c]=excluded
        result['descriptive'][c]=describe(vals,config.get('confidence',.95)) if vals else {'n':0,'status':'no_finite_observations'}
    for spec in config.get('inference',[]):
        kind=spec['kind'];c=spec.get('value');item={'specification':spec};confidence=spec.get('confidence',config.get('confidence',.95))
        if not 0<float(confidence)<1:raise ValueError('Confidence level must be between 0 and 1')
        if kind=='group_compare':
            groups=spec['groups'];g=spec['group'];method=spec.get('method','welch' if len(groups)==2 else 'welch_anova')
            if len(groups)<2 or len(set(map(str,groups)))!=len(groups):raise ValueError('At least two distinct requested groups required')
            samples=[[r[c] for r in rows if str(r[g])==str(v) and r.get(c) not in (None,'')] for v in groups]
            if method=='paired':
                key=spec.get('subject_key')
                if not key:raise ValueError('Paired inference requires explicit subject_key and ID alignment')
                keys=[key] if isinstance(key,str) else key
                if not isinstance(keys,list) or not keys or any(not isinstance(k,str) for k in keys):raise ValueError('Invalid subject_key')
                if len(groups)!=2:raise ValueError('Paired t test requires exactly two groups')
                indexed=[]
                for group in groups:
                    mapping={}
                    for row in rows:
                        if str(row[g])!=str(group):continue
                        if any(row.get(k) in (None,'') for k in keys):raise ValueError('Paired subject identifier missing')
                        ident=tuple(row[k] for k in keys)
                        if ident in mapping:raise ValueError('Duplicate subject within group; resolve repeated-measures design explicitly')
                        mapping[ident]=row.get(c)
                    indexed.append(mapping)
                paired=[k for k,v in indexed[0].items() if k in indexed[1] and v not in (None,'') and indexed[1][k] not in (None,'')]
                samples=[[m[k] for k in paired] for m in indexed]
                item['pairing']={'subject_keys':keys,'aligned_complete_ids':[list(k) for k in paired],
                  'excluded_or_unmatched_ids':[[list(k) for k in m if k not in paired] for m in indexed]}
            if len(samples)==2:item['result']=compare(*samples,method=method,confidence=confidence)
            elif spec.get('method')=='kruskal':
                test=stats.kruskal(*(finite(a) for a in samples));n=sum(map(len,samples));k=len(samples)
                item['result']={'method':'kruskal_wallis','h':float(test.statistic),'p':float(test.pvalue),'epsilon_squared':max(0.,(float(test.statistic)-k+1)/(n-k)),'groups':groups}
            elif method in {'welch','welch_anova'}:
                from statsmodels.stats.oneway import anova_oneway
                test=anova_oneway([finite(a) for a in samples],use_var='unequal')
                item['result']={'method':'welch_anova','f':float(test.statistic),'df':[float(x) for x in test.df],'p':float(test.pvalue),'groups':groups}
            else:raise ValueError('Unsupported group method '+str(method))
        elif kind=='correlation':
            method=spec.get('method','pearson')
            if method not in {'pearson','spearman'}:raise ValueError('Unsupported correlation method '+str(method))
            pairs=[(r[spec['x']],r[spec['y']]) for r in rows if r.get(spec['x']) not in (None,'') and r.get(spec['y']) not in (None,'')]
            x=finite([z[0] for z in pairs]);y=finite([z[1] for z in pairs])
            if len(x)<4 or np.ptp(x)==0 or np.ptp(y)==0:raise ValueError('Correlation requires >=4 nonconstant aligned pairs')
            if spec.get('method','pearson')=='spearman':
                test=stats.spearmanr(x,y);r=float(test.statistic)
                rng=np.random.default_rng(2026);boots=[]
                for _ in range(1000):
                    ix=rng.integers(0,len(x),len(x))
                    if np.ptp(x[ix]) and np.ptp(y[ix]):boots.append(float(stats.spearmanr(x[ix],y[ix]).statistic))
                ci=[float(v) for v in np.quantile(boots,[(1-confidence)/2,(1+confidence)/2])] if boots else None;ci_method='percentile bootstrap, seed=2026'
            else:test=stats.pearsonr(x,y);r=float(test.statistic);cint=test.confidence_interval(confidence_level=confidence);ci=[float(cint.low),float(cint.high)];ci_method='Fisher transform'
            item['result']={'method':spec.get('method','pearson'),'n':len(x),'r':r,'p':float(test.pvalue),'ci':ci,'ci_method':ci_method,'confidence_level':confidence,'causality_claimed':False}
        elif kind=='ols':
            import statsmodels.api as sm
            cols=spec['predictors'];target=spec['target'];complete=[r for r in rows if all(r.get(c) not in (None,'') for c in [*cols,target])]
            x=np.asarray([[float(r[c]) for c in cols] for r in complete]);y=finite([r[target] for r in complete]);design=sm.add_constant(x,has_constant='add')
            if len(y)<=design.shape[1] or np.linalg.matrix_rank(design)<design.shape[1]:raise ValueError('OLS sample size/rank inadequate')
            model=sm.OLS(y,design).fit(cov_type='HC3')
            item['result']={'method':'OLS HC3','n':len(y),'terms':['intercept',*cols],'coefficients':model.params.tolist(),'confidence_intervals':model.conf_int(alpha=1-confidence).tolist(),'confidence_level':confidence,'pvalues':model.pvalues.tolist(),'r_squared':float(model.rsquared),'residual_df':float(model.df_resid),'causality_claimed':False}
        else:raise ValueError('Unsupported inference '+kind+'; implement actual requested design, do not substitute a different test')
        result['inference'].append(item)
    pitems=[x for x in result['inference'] if 'p' in x['result']]
    if pitems:
        for item,adj in zip(pitems,holm([x['result']['p'] for x in pitems])):item['result']['p_holm_across_requested_tests']=adj
    result['warnings'].append('Missing observations excluded per reported field/test; no imputation. Sampling independence and scientific interpretation require task-specific review.')
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['clean','analyze','query']);p.add_argument('--input',required=True);p.add_argument('--config',required=True);p.add_argument('--out',required=True)
    a=p.parse_args();cfg=load(a.config);out=Path(a.out);out.mkdir(parents=True,exist_ok=True);rows=read_table(a.input,**cfg.get('reader',{}))
    if a.command=='clean':
        rows,d=clean(rows,cfg);write_table(out/'cleaned.csv',rows,list(rows[0]) if rows else cfg.get('required_columns',[]));d['source_sha256']=sha(a.input);d['rules_sha256']=sha(a.config);save(out/'quality.json',d)
    elif a.command=='query':write_table(out/'query.csv',rows);save(out/'query-evidence.json',{'source_sha256':sha(a.input),'reader':cfg.get('reader',{}),'rows':len(rows),'columns':list(rows[0]) if rows else []})
    else:d=analyze(rows,cfg);d['source_sha256']=sha(a.input);d['configuration_sha256']=sha(a.config);save(out/'statistics.json',d)
    print(json.dumps({'status':'completed','rows':len(rows),'out':str(out)},ensure_ascii=False))
if __name__=='__main__':main()
