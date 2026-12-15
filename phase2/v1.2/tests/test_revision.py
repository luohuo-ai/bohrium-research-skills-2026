import copy,json,os,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'common'))
import data_tools as dt,slide_tools as st,pipeline_tools as pp
import plot_tools as plots
from runtime_tools import save,load

class Revision(unittest.TestCase):
 def setUp(self):
  (R/'test-output').mkdir(exist_ok=True);self.tmp=tempfile.TemporaryDirectory(dir=R/'test-output');self.p=Path(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def test_pipeline_old_file_not_evidence_of_new_execution(self):
  (self.p/'result.json').write_text('{"old":true}')
  r=pp.run({'stages':[{'id':'analyze','command':['$PYTHON','-c','pass'],'outputs':['result.json']}]},self.p)
  self.assertEqual(r['status'],'failed')
 def test_pipeline_changed_upstream_invalidates_dependent_cache(self):
  (self.p/'input.txt').write_text('one');a=self.p/'a.py';b=self.p/'b.py'
  a.write_text("from pathlib import Path\nPath('middle.txt').write_text(Path('input.txt').read_text())\n")
  b.write_text("from pathlib import Path\nPath('result.txt').write_text(Path('middle.txt').read_text())\n")
  plan={'stages':[{'id':'a','command':['$PYTHON',str(a)],'inputs':['input.txt','a.py'],'outputs':['middle.txt']},{'id':'b','depends_on':['a'],'command':['$PYTHON',str(b)],'inputs':['b.py'],'outputs':['result.txt']}]}
  pp.run(plan,self.p);(self.p/'input.txt').write_text('two');r=pp.run(plan,self.p)
  self.assertEqual((self.p/'result.txt').read_text(),'two');self.assertFalse(r['stages']['b']['cache_hit'])
 def test_whole_text_edit_preserves_unchanged_scientific_subscript(self):
  from pptx import Presentation
  from pptx.oxml.xmlchemy import OxmlElement
  p=Presentation();s=p.slides.add_slide(p.slide_layouts[1]);s.shapes.title.text='Source';body=s.placeholders[1];tf=body.text_frame;tf.clear();q=tf.paragraphs[0]
  for text,baseline in [('Cold CO',None),('2','-25000'),(' response',None)]:
   r=q.add_run();r.text=text
   if baseline:r._r.get_or_add_rPr().set('baseline',baseline)
  before=self.p/'before.pptx';after=self.p/'after.pptx';p.save(before)
  st.edit(before,[{'slide':1,'shape_id':body.shape_id,'action':'replace_text','expected_before':'Cold CO2 response','text':'Warm CO2 response'}],after)
  p=Presentation(after);runs=p.slides[0].placeholders[1].text_frame.paragraphs[0].runs
  self.assertTrue(any('2' in r.text and r._r.get_or_add_rPr().get('baseline')=='-25000' for r in runs))
 def test_template_rules_bind_actual_placeholder_ids_and_boxes(self):
  from pptx import Presentation
  from pptx.util import Inches
  src=Presentation();s=src.slides.add_slide(src.slide_layouts[1]);s.shapes.title.text='A source-supported claim';s.placeholders[1].text='Evidence'
  a=self.p/'src.pptx';src.save(a);target=Presentation();layout=target.slide_layouts[1]
  for ph in layout.placeholders:
   if ph.placeholder_format.idx==0:ph._element.xpath('.//p:ph')[0].set('idx','7');ph.left=Inches(1);ph.top=Inches(.4);ph.width=Inches(8);ph.height=Inches(.8)
   elif ph.placeholder_format.idx==1:ph._element.xpath('.//p:ph')[0].set('idx','9')
  b=self.p/'template.pptx';target.save(b);out=self.p/'adapted.pptx'
  st.adapt(a,b,{'layout':1,'apply_template_rules':True},out)
  result=Presentation(out);title=next((s for s in result.slides[0].shapes if s.has_text_frame and s.text=='A source-supported claim'),None)
  self.assertIsNotNone(title);self.assertEqual(title.placeholder_format.idx,7);self.assertEqual(title.left,Inches(1));self.assertEqual(title.width,Inches(8))
 def test_declared_row_units_convert_value_and_unit_with_audit(self):
  rows=[{'id':'a','x':'1000','u':'ug/L'},{'id':'b','x':'2','u':'mg/L'},{'id':'c','x':'3','u':'unknown'}]
  cfg={'columns':{'x':{'type':'number','unit_column':'u','target_unit':'mg/L','unit_conversions':{'ug/L':{'factor':'.001'},'mg/L':{'factor':'1'}}}}}
  result,report=dt.clean(rows,cfg);self.assertEqual(result[0]['x'],'1.000');self.assertEqual(result[0]['u'],'mg/L');self.assertEqual(result[2],rows[2]);self.assertTrue(any(x['kind']=='unknown_unit' for x in report['issues']))
 def test_histogram_real_counts_and_exports(self):
  rows=[{'x':v} for v in [1,2,2,3,4]]
  try:d=plots.draw(rows,{'kind':'histogram','x':'x','bins':[0,2,4,6],'name':'distribution'},self.p)
  except ValueError as exc:self.fail('Histogram required by distribution task unavailable: '+str(exc))
  derived=dt.read_table(self.p/'distribution-derived.csv');self.assertEqual(sum(int(x['count']) for x in derived),5);self.assertEqual(len(d['files']),3)
 def test_datetime_line_uses_declared_order_and_keeps_original_dates(self):
  rows=[{'time':'2026-01-03','value':'3'},{'time':'2026-01-01','value':'1'}]
  try:d=plots.draw(rows,{'kind':'line','xtype':'datetime','x':'time','y':'value','name':'timeline'},self.p)
  except ValueError as exc:self.fail('Valid declared datetime series failed: '+str(exc))
  self.assertEqual(d['included_rows'],2);self.assertEqual(dt.read_table(self.p/'timeline-plotted-data.csv'),rows)
 def test_statistics_deliver_finite_subset_and_explicit_exclusions(self):
  import importlib.util
  self.assertIsNotNone(importlib.util.find_spec('research_delivery'),'Executable statistics/report workflow missing')
  from research_delivery import analyze_complete
  rows=[{'g':g,'x':x} for g,vals in [('A',[1,2,3,'NA']),('B',[4,5,6])] for x in vals]
  d=analyze_complete(rows,{'numeric_columns':['x'],'units':{'x':'mg/L'},'inference':[{'kind':'group_compare','value':'x','group':'g','groups':['A','B'],'method':'welch'}]})
  self.assertEqual(d['tests'][0]['source_rows_used'],[1,2,3,5,6,7]);self.assertEqual(d['tests'][0]['result']['n_a'],3);self.assertEqual(d['tests'][0]['exclusions'][0]['source_row'],4);self.assertEqual(d['units']['x'],'mg/L');json.dumps(d,allow_nan=False)
 def test_statistics_used_rows_match_only_requested_groups(self):
  from research_delivery import analyze_complete
  rows=[{'g':g,'x':v} for g in ['A','B','C'] for v in [1,2,3]]
  d=analyze_complete(rows,{'inference':[{'kind':'group_compare','value':'x','group':'g','groups':['A','B'],'method':'welch'}]})
  self.assertEqual(d['tests'][0]['source_rows_used'],[1,2,3,4,5,6]);self.assertEqual(len(d['tests'][0]['exclusions']),3)
 def test_requested_confidence_level_is_applied_and_recorded(self):
  rows=[{'g':g,'x':v} for g in ['A','B'] for v in [1,2,3,4]]
  d=dt.analyze(rows,{'inference':[{'kind':'group_compare','value':'x','group':'g','groups':['A','B'],'method':'welch','confidence':.90}]})
  self.assertEqual(d['inference'][0]['result']['confidence_level'],.90)
 def test_all_failed_statistics_cli_does_not_signal_success(self):
  import subprocess
  rows=[{'g':g,'x':1} for g in ['A','B'] for _ in range(3)];data=self.p/'data.csv';dt.write_table(data,rows);cfg=self.p/'analysis.json';save(cfg,{'inference':[{'kind':'group_compare','value':'x','group':'g','groups':['A','B'],'method':'welch'}]})
  proc=subprocess.run([sys.executable,str(R/'common/research_delivery.py'),'statistics','--input',str(data),'--config',str(cfg),'--out',str(self.p/'out')],capture_output=True,text=True)
  self.assertNotEqual(proc.returncode,0);self.assertEqual(load(self.p/'out/statistics.json')['status'],'partial')
 def test_failed_chart_run_replaces_old_success_manifest(self):
  from research_delivery import chart_delivery
  data=self.p/'data.csv';dt.write_table(data,[{'x':1,'y':2},{'x':2,'y':3},{'x':3,'y':5}]);cfg=self.p/'charts.json';out=self.p/'out'
  save(cfg,{'charts':[{'kind':'scatter','x':'x','y':'y','name':'first'}]});chart_delivery(data,cfg,out)
  save(cfg,{'charts':[{'kind':'scatter','x':'x','y':'y','name':'first','title':'New run'},{'kind':'invalid','x':'x','y':'y','name':'second'}]})
  with self.assertRaises(ValueError):chart_delivery(data,cfg,out)
  record=load(out/'chart-index.json');self.assertFalse(record['all_generated']);self.assertEqual(record['status'],'failed');self.assertEqual(load(out/'used-configuration.json')['charts'][1]['kind'],'invalid')
 def test_pairwise_tests_have_unique_traceable_ids(self):
  from research_delivery import analyze_complete
  rows=[{'g':g,'x':x} for g in ['A','B','C'] for x in [1,2,4,5]]
  report=analyze_complete(rows,{'inference':[{'id':'three','kind':'group_compare','value':'x','group':'g','groups':['A','B','C'],'method':'welch_anova','pairwise':True}]});ids=[x['test_id'] for x in report['tests']];self.assertEqual(len(ids),len(set(ids)))
 def test_two_column_template_uses_distinct_actual_placeholders(self):
  from pptx import Presentation
  source=Presentation();slide=source.slides.add_slide(source.slide_layouts[3]);slide.shapes.title.text='Two columns';slide.placeholders[1].text='Left evidence';slide.placeholders[2].text='Right evidence';a=self.p/'source.pptx';source.save(a)
  target=Presentation()
  for ph in target.slide_layouts[3].placeholders:
   if ph.placeholder_format.idx in [0,1,2]:ph._element.xpath('.//p:ph')[0].set('idx',str({0:7,1:42,2:43}[ph.placeholder_format.idx]))
  b=self.p/'target.pptx';target.save(b);out=self.p/'out.pptx';st.adapt(a,b,{'layout':3,'apply_template_rules':True},out)
  p=Presentation(out);indices=[s.placeholder_format.idx for s in p.slides[0].placeholders if s.has_text_frame and s.text in ['Left evidence','Right evidence']];self.assertEqual(set(indices),{42,43})
 def test_inherited_theme_removes_all_explicit_font_overrides(self):
  from pptx import Presentation
  from pptx.dml.color import RGBColor
  from pptx.util import Pt
  source=Presentation();slide=source.slides.add_slide(source.slide_layouts[1]);slide.shapes.title.text='Result';body=slide.placeholders[1];body.text_frame.clear();q=body.text_frame.paragraphs[0]
  for text in ['A ','CO','2']:
   r=q.add_run();r.text=text;r.font.name='Arial';r.font.size=Pt(22);r.font.color.rgb=RGBColor.from_string('AA2200')
  a=self.p/'s.pptx';source.save(a);target=Presentation();b=self.p/'t.pptx';target.save(b);out=self.p/'o.pptx';st.adapt(a,b,{'layout':1,'apply_template_rules':True,'inherit_theme':True},out)
  p=Presentation(out);body=next(s for s in p.slides[0].shapes if s.has_text_frame and s.text=='A CO2')
  self.assertTrue(all(r.font.name is None and r.font.size is None and r._r.get_or_add_rPr().find('{http://schemas.openxmlformats.org/drawingml/2006/main}solidFill') is None for r in body.text_frame.paragraphs[0].runs))
 def test_render_audit_counts_repeated_paragraphs_once_each(self):
  from pptx import Presentation
  from presentation_audit import audit_rendered_text
  import fitz
  p=Presentation();slide=p.slides.add_slide(p.slide_layouts[1]);slide.shapes.title.text='Result';slide.placeholders[1].text='Repeated evidence\nRepeated evidence\nRepeated evidence';deck=self.p/'deck.pptx';p.save(deck)
  d=fitz.open();page=d.new_page(width=720,height=540);page.insert_text((40,40),'Result');page.insert_text((50,140),'Repeated evidence');pdf=self.p/'partial.pdf';d.save(pdf);d.close();report=audit_rendered_text(deck,pdf);self.assertFalse(report['text_coverage_pass'])
 def test_render_audit_checks_visible_chart_labels(self):
  from pptx import Presentation
  from presentation_audit import audit_rendered_text
  from pptx.chart.data import CategoryChartData
  from pptx.enum.chart import XL_CHART_TYPE
  from pptx.util import Inches
  import fitz
  p=Presentation();slide=p.slides.add_slide(p.slide_layouts[5]);slide.shapes.title.text='Result';data=CategoryChartData();data.categories=['Control','Treatment'];data.add_series('Response',[12,18]);slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED,Inches(1),Inches(2),Inches(8),Inches(.25),data);deck=self.p/'deck.pptx';p.save(deck)
  d=fitz.open();page=d.new_page(width=720,height=540);page.insert_text((40,40),'Result');pdf=self.p/'missing-chart.pdf';d.save(pdf);d.close();report=audit_rendered_text(deck,pdf);self.assertFalse(report['text_coverage_pass']);self.assertTrue(report['manual_visual_review'])
 def test_paper_evidence_wrong_quote_or_page_not_certified(self):
  import importlib.util
  self.assertIsNotNone(importlib.util.find_spec('presentation_audit'),'Source evidence and actual render auditor missing')
  from presentation_audit import verify_evidence
  import fitz
  path=self.p/'paper.pdf';d=fitz.open();d.new_page().insert_text((30,40),'Measured value: 12.34 mg/L.');d.save(path);d.close()
  plan={'slides':[{'title':'A claim','sources':[{'file':str(path),'page':2,'quote':'Measured value: 99 mg/L.'}]}]}
  r=verify_evidence(plan,[self.p]);self.assertFalse(r['structural_pass']);self.assertTrue(r['issues'])
 def test_actual_pdf_text_audit_detects_a_truncated_scientific_number(self):
  import importlib.util
  self.assertIsNotNone(importlib.util.find_spec('presentation_audit'),'Actual render text-coverage auditor missing')
  from presentation_audit import audit_rendered_text
  from pptx import Presentation
  import fitz
  p=Presentation();s=p.slides.add_slide(p.slide_layouts[1]);s.shapes.title.text='Result';s.placeholders[1].text='Concentration: 12.34 mg/L';deck=self.p/'deck.pptx';p.save(deck)
  pdf=self.p/'incorrect.pdf';d=fitz.open();page=d.new_page();page.insert_text((30,40),'Result');page.insert_text((30,80),'Concentration: 12.3 mg/L');d.save(pdf);d.close()
  r=audit_rendered_text(deck,pdf);self.assertFalse(r['text_coverage_pass']);self.assertTrue(r['slides'][0]['missing_text'])

if __name__=='__main__':unittest.main()
