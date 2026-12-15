#!/usr/bin/env python3
"""Reproducible charts from explicit columns, units, encodings and error definitions."""
import argparse,datetime,math,warnings
from pathlib import Path
from runtime_tools import load,save,sha,file_info
from data_tools import read_table,write_table,describe,finite
PALETTE=['#0072B2','#D55E00','#009E73','#CC79A7','#E69F00','#56B4E9','#000000']

def draw(rows,spec,outdir):
    import numpy as np
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    out=Path(outdir);out.mkdir(parents=True,exist_ok=True)
    width=float(spec.get('width_mm',160));height=float(spec.get('height_mm',100));dpi=int(spec.get('dpi',300));font=spec.get('font','DejaVu Sans')
    font_manager.findfont(font_manager.FontProperties(family=font),fallback_to_default=False)
    rc={'font.family':font,'font.size':float(spec.get('font_size',10)),'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'ps.fonttype':42,'svg.fonttype':'none','axes.unicode_minus':True}
    filtered=[];excluded=[];kind=spec['kind'];x=spec.get('x');y=spec.get('y');group=spec.get('group');required=spec.get('columns') if kind=='correlation' else [c for c in [x,y,group] if c]
    is_date=spec.get('xtype')=='datetime'
    if is_date and kind!='line':raise ValueError('Declared datetime x is supported for ordered line plots')
    def xvalue(row):return datetime.datetime.fromisoformat(str(row[x]).replace('Z','+00:00')) if is_date else float(row[x])
    if kind=='summary_errorbar':required=[x,y,spec['lower'],spec['upper']]+([spec['n']] if spec.get('n') else [])
    numeric=set(spec.get('columns',[])) if kind=='correlation' else {c for c in [y,x if kind in {'scatter','line','histogram'} and not is_date else None] if c}
    if kind=='summary_errorbar':numeric.update(c for c in [spec['lower'],spec['upper'],spec.get('n')] if c)
    for i,row in enumerate(rows,1):
        try:
            if any(row.get(c) is None or row.get(c)=='' for c in required):raise ValueError('missing')
            for c in numeric:
                if not math.isfinite(float(row[c])):raise ValueError('nonfinite')
            if is_date:xvalue(row)
            filtered.append(row)
        except (ValueError,TypeError):excluded.append(i)
    if not filtered:raise ValueError('No usable observations for chart')
    clipped=[]
    if spec.get('ylim') and y:
        lo,hi=map(float,spec['ylim'])
        if not lo<hi:raise ValueError('ylim must be increasing')
        for i,row in enumerate(rows,1):
            if row not in filtered:continue
            values=[float(row[y])]+([float(row[spec['lower']]),float(row[spec['upper']])] if kind=='summary_errorbar' else [])
            if min(values)<lo or max(values)>hi:clipped.append(i)
        if clipped and not spec.get('allow_clipping',False):raise ValueError('Requested ylim would clip observations or intervals; revise limits or explicitly declare clipping')
    if is_date and len({xvalue(r).tzinfo is None for r in filtered})>1:raise ValueError('Do not mix timezone-aware and timezone-naive observations; apply the actual dictionary timezone explicitly')
    derived=[];captions=[]
    with matplotlib.rc_context(rc),warnings.catch_warnings(record=True) as ws:
        warnings.simplefilter('always')
        fig,ax=plt.subplots(figsize=(width/25.4,height/25.4),layout='constrained')
        if kind=='summary_errorbar':
            if not spec.get('interval_definition'):raise ValueError('Published/summary intervals need their actual interval_definition; do not infer SD, SEM or CI')
            cats=[str(r[x]) for r in filtered]
            if len(cats)!=len(set(cats)):raise ValueError('Summary categories are not unique; specify a series encoding explicitly')
            means=np.array([float(r[y]) for r in filtered]);low=np.array([float(r[spec['lower']]) for r in filtered]);high=np.array([float(r[spec['upper']]) for r in filtered])
            if np.any(low>means) or np.any(high<means):raise ValueError('Summary interval endpoints must contain the reported estimate')
            if spec.get('yscale')=='log' and np.any(low<=0):raise ValueError('Nonpositive summary interval on log axis')
            ax.errorbar(range(len(cats)),means,yerr=[means-low,high-means],fmt='o',color=PALETTE[0],capsize=4);ax.set_xticks(range(len(cats)),cats)
            derived=[{'group':c,'estimate':float(m),'lower':float(a),'upper':float(b),'interval_definition':spec['interval_definition']} for c,m,a,b in zip(cats,means,low,high)]
            captions.append('Reported summary estimates and '+spec['interval_definition']+' intervals are reproduced directly; no raw replicates, new uncertainty estimates or significance tests were fabricated.')
        elif kind=='histogram':
            groups=list(dict.fromkeys(str(r[group]) for r in filtered)) if group else ['all']
            edges=np.histogram_bin_edges(finite([r[x] for r in filtered]),bins=spec.get('bins','auto'))
            for i,g in enumerate(groups):
                vals=finite([r[x] for r in filtered if not group or str(r[group])==g]);counts,_=np.histogram(vals,bins=edges)
                ax.hist(vals,bins=edges,histtype='step',linewidth=1.5,color=PALETTE[i%7],label=g if group else None)
                derived.extend({'group':g,'lower':float(edges[j]),'upper':float(edges[j+1]),'count':int(v)} for j,v in enumerate(counts))
            if group:ax.legend(frameon=False)
            captions.append('Histogram of original complete observations, n='+str(len(filtered))+'. Common bin edges across groups; bins left-closed/right-open except the final right-closed bin. Counts, not experimental uncertainty.')
        elif kind=='scatter':
            groups=list(dict.fromkeys(str(r[group]) for r in filtered)) if group else ['all']
            for i,g in enumerate(groups):
                rr=[r for r in filtered if not group or str(r[group])==g]
                ax.scatter([float(r[x]) for r in rr],[float(r[y]) for r in rr],label=g if group else None,c=PALETTE[i%len(PALETTE)],marker=['o','s','^','D','v','P','X'][i%7],s=24,alpha=.8,edgecolors='white',linewidths=.3)
            if group:ax.legend(frameon=False)
            captions.append('Points are original complete observations; no fitted causal relationship implied.')
        elif kind=='line':
            groups=list(dict.fromkeys(str(r[group]) for r in filtered)) if group else ['all']
            for i,g in enumerate(groups):
                rr=sorted([r for r in filtered if not group or str(r[group])==g],key=xvalue)
                if len({xvalue(r) for r in rr})!=len(rr):raise ValueError('Repeated x within series: define replicate aggregation before connecting a line')
                ax.plot([xvalue(r) for r in rr],[float(r[y]) for r in rr],label=g if group else None,color=PALETTE[i%7],marker=['o','s','^','D','v','P','X'][i%7],markersize=4,linewidth=1.3)
            if group:ax.legend(frameon=False)
            captions.append('Lines connect observations ordered by the declared numeric/time coordinate; no interpolation claim.')
        elif kind in {'box','group_mean'}:
            groups=spec.get('order') or list(dict.fromkeys(str(r[x]) for r in filtered))
            actual_groups={str(r[x]) for r in filtered}
            if len(set(map(str,groups)))!=len(groups) or set(map(str,groups))!=actual_groups:raise ValueError('Category order must include every observed group exactly once; filter data explicitly before plotting a subset')
            arrays=[finite([r[y] for r in filtered if str(r[x])==str(g)]) for g in groups]
            if any(not len(a) for a in arrays):raise ValueError('A requested category has no observations')
            if kind=='box':
                bp=ax.boxplot(arrays,positions=np.arange(len(groups)),widths=.5,patch_artist=True,showfliers=False)
                for i,patch in enumerate(bp['boxes']):patch.set_facecolor(PALETTE[i%7]);patch.set_alpha(.28)
                rng=np.random.default_rng(2026)
                for i,a in enumerate(arrays):ax.scatter(i+rng.uniform(-.13,.13,len(a)),a,s=12,c=PALETTE[i%7],alpha=.65,linewidths=0)
                captions.append('Boxes: median and IQR, whiskers within 1.5 IQR; all observations shown, including outliers. Seed 2026 affects horizontal jitter only.')
            else:
                error=spec.get('error')
                if error not in {'sd','sem','ci95','none'}:raise ValueError('group_mean requires explicit error=sd/sem/ci95/none')
                ds=[describe(a) for a in arrays];means=np.array([d['mean'] for d in ds]);interval=[]
                for d in ds:
                    if error!='none' and d['n']<2:raise ValueError('Cannot estimate uncertainty from a singleton group')
                    if error=='sd':lo,hi=d['mean']-d['sd'],d['mean']+d['sd']
                    elif error=='sem':lo,hi=d['mean']-d['sd']/math.sqrt(d['n']),d['mean']+d['sd']/math.sqrt(d['n'])
                    elif error=='ci95':lo,hi=d['mean_ci']
                    else:lo=hi=d['mean']
                    interval.append([lo,hi])
                ci=np.array(interval)
                if spec.get('yscale')=='log' and np.any(ci<=0):raise ValueError('Uncertainty interval reaches nonpositive values on log axis; use an appropriate explicit model/interval or linear axis')
                ax.errorbar(range(len(groups)),means,yerr=[means-ci[:,0],ci[:,1]-means],fmt='o',color=PALETTE[0],capsize=4)
                derived=[{'group':g,'n':d['n'],'mean':d['mean'],'lower':lo,'upper':hi,'error':error} for g,d,(lo,hi) in zip(groups,ds,interval)]
                captions.append('Points: group means; error bars: '+error+'. Independent-observation assumption must be justified from task design.')
            ax.set_xticks(range(len(groups)),[str(g) for g in groups]);captions.append('Group n: '+', '.join(str(g)+'='+str(len(a)) for g,a in zip(groups,arrays)))
        elif kind=='correlation':
            cols=spec['columns'];arr=np.array([[float(r[c]) for c in cols] for r in filtered])
            if len(arr)<3 or any(np.ptp(arr[:,j])==0 for j in range(len(cols))):raise ValueError('Correlation matrix requires >=3 complete rows and nonconstant columns')
            corr=np.corrcoef(arr,rowvar=False);im=ax.imshow(corr,vmin=-1,vmax=1,cmap='RdBu_r');fig.colorbar(im,ax=ax,label='Pearson r')
            ax.set_xticks(range(len(cols)),cols,rotation=35,ha='right');ax.set_yticks(range(len(cols)),cols)
            for i in range(len(cols)):
                for j in range(len(cols)):ax.text(j,i,f'{corr[i,j]:.2f}',ha='center',va='center',color='white' if abs(corr[i,j])>.6 else 'black')
            derived=[{'row':c,**{k:float(corr[i,j]) for j,k in enumerate(cols)}} for i,c in enumerate(cols)];captions.append('Pearson correlation on listwise-complete observations, n='+str(len(arr))+'. Correlation does not establish causation.')
        else:raise ValueError('Unknown chart type; implement actual requested chart rather than substituting one')
        clipped_intervals=[]
        if spec.get('ylim'):
            lo,hi=map(float,spec['ylim'])
            clipped_intervals=[r.get('group') for r in derived if 'lower' in r and 'upper' in r and kind!='histogram' and (float(r['lower'])<lo or float(r['upper'])>hi)]
            if clipped_intervals and not spec.get('allow_clipping',False):raise ValueError('Requested ylim would clip derived uncertainty intervals; revise limits or explicitly declare clipping')
        if kind!='correlation':
            ax.set_xlabel(spec.get('xlabel',x or ''));ax.set_ylabel(spec.get('ylabel',y or 'Count' if kind=='histogram' else y or ''));ax.grid(axis='y',alpha=.16);ax.set_axisbelow(True)
            if spec.get('yscale')=='log':
                if kind=='histogram':raise ValueError('Histogram log-count display requires an explicit zero-count policy; use linear counts by default')
                if any(float(r[y])<=0 for r in filtered):raise ValueError('Log axis cannot silently omit zero/negative observations')
                ax.set_yscale('log');captions.append('Y axis is logarithmic.')
            if spec.get('ylim'):ax.set_ylim(*spec['ylim'])
        if spec.get('title'):ax.set_title(spec['title'],loc='left',fontweight='bold',pad=10)
        files=[];stem=spec.get('name','figure')
        if Path(stem).name!=stem:raise ValueError('name must be a file stem')
        for fmt in spec.get('formats',['svg','pdf','png']):
            if fmt not in {'svg','pdf','png','tiff','eps'}:raise ValueError('Unsupported export format')
            target=out/(stem+'.'+fmt);fig.savefig(target,dpi=dpi,facecolor='white');files.append(file_info(target))
        plt.close(fig);warn=[str(w.message) for w in ws]
    if any('Glyph' in x and 'missing' in x for x in warn):raise ValueError('Missing font glyphs in actual export: '+str(warn[:3]))
    write_table(out/(stem+'-plotted-data.csv'),filtered)
    if derived:write_table(out/(stem+'-derived.csv'),derived)
    if clipped or clipped_intervals:captions.append('Axis limits explicitly clip original rows '+str(clipped)+' or interval groups '+str(clipped_intervals)+'; consult the full plotted-data ledger.')
    (out/(stem+'-caption.txt')).write_text(' '.join(captions)+'\n'+spec.get('caption',''),encoding='utf-8')
    record={'kind':kind,'files':files,'included_rows':len(filtered),'excluded_source_rows':excluded,'explicitly_clipped_source_rows':clipped,'explicitly_clipped_interval_groups':clipped_intervals,'spec':spec,'caption':' '.join(captions),'warnings':warn}
    save(out/(stem+'-provenance.json'),record);return record

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',required=True);p.add_argument('--config',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    spec=load(a.config);d=draw(read_table(a.input,**spec.get('reader',{})),spec,a.out);d['source_sha256']=sha(a.input);save(Path(a.out)/'plot-run.json',d)
if __name__=='__main__':main()
