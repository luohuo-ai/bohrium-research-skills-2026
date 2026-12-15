import json,os,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'common'))
import data_tools as dt,figure_tools as ft,pipeline_tools as pt,plot_tools as plots,slide_tools as st
from research_delivery import cleaning_delivery,statistics_delivery,analyze_complete
from runtime_tools import save,load
from export_artwork import export,normalize_requirements

class Revision12(unittest.TestCase):
 def setUp(self):
  root=R/'test-output';root.mkdir(exist_ok=True);self.tmp=tempfile.TemporaryDirectory(dir=root);self.p=Path(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def csv(self,rows,name='source.csv'):
  path=self.p/name;dt.write_table(path,rows);return path
 def test_excel_duplicate_header_does_not_silently_overwrite_values(self):
  import openpyxl
  book=openpyxl.Workbook();book.active.append(['id','x','x']);book.active.append([1,2,3]);p=self.p/'bad.xlsx';book.save(p);book.close()
  with self.assertRaisesRegex(ValueError,'header'):dt.read_table(p)
 def test_normalized_missing_key_is_not_merged(self):
  rows=[{'id':'NA','x':1},{'id':'NA','x':2}]
  with self.assertRaisesRegex(ValueError,'key missing'):dt.clean(rows,{'columns':{'id':{'missing_tokens':['NA']}},'deduplicate':{'keys':['id'],'action':'keep_first'}})
 def test_conflicting_duplicate_and_unknown_unit_are_reported_not_ready(self):
  rows=[{'id':'a','x':1,'u':'? '},{'id':'a','x':2,'u':'? '}];p=self.csv(rows);c=self.p/'rules.json'
  save(c,{'columns':{'x':{'type':'number','unit_column':'u','target_unit':'mg','unit_conversions':{'mg':{'factor':1}}}},'deduplicate':{'keys':['id'],'action':'flag'}})
  report=cleaning_delivery(p,c,self.p/'out');self.assertFalse(report['analysis_ready_without_review']);self.assertTrue(any('x' in x.get('conflicting_columns',[]) for x in report['issues']));self.assertEqual(report['output_rows'],2)
 def test_statistics_report_has_actual_descriptive_and_estimate_direction(self):
  rows=[{'g':g,'x':v} for g,vals in [('A',[1,2,3]),('B',[4,6,8])] for v in vals];p=self.csv(rows);c=self.p/'stats.json';save(c,{'numeric_columns':['x'],'inference':[{'kind':'group_compare','value':'x','group':'g','groups':['A','B'],'method':'welch'}]})
  r=statistics_delivery(p,c,self.p/'out');text=(self.p/'out/statistics-report.md').read_text();self.assertIn('Descriptive statistics',text);self.assertIn('Estimated A minus B: -4.0',text);self.assertEqual(dt.read_table(self.p/'out/test-summary.csv')[0]['estimate'],'-4.0')
 def test_pipeline_hashes_executed_script_and_declared_imports(self):
  a=self.p/'a.py';helper=self.p/'helper.txt';helper.write_text('version1');a.write_text("from pathlib import Path\nPath('out.txt').write_text('one')\n")
  plan={'stages':[{'id':'a','command':['$PYTHON',str(a)],'code_files':[str(helper)],'outputs':['out.txt']}]}
  self.assertEqual(pt.run(plan,self.p)['status'],'completed');a.write_text("from pathlib import Path\nPath('out.txt').write_text('two')\n")
  r=pt.run(plan,self.p);self.assertFalse(r['stages']['a']['cache_hit']);self.assertEqual((self.p/'out.txt').read_text(),'two');helper.write_text('version2');self.assertFalse(pt.run(plan,self.p)['stages']['a']['cache_hit'])
 def test_summary_intervals_are_actual_not_pseudoreplicated(self):
  r=plots.draw([{'g':'A','m':2,'lo':1,'hi':3},{'g':'B','m':5,'lo':4,'hi':7}],{'kind':'summary_errorbar','x':'g','y':'m','lower':'lo','upper':'hi','interval_definition':'reported 90% CI','name':'summary'},self.p)
  d=dt.read_table(self.p/'summary-derived.csv');self.assertEqual(d[1]['upper'],'7.0');self.assertIn('no raw replicates',r['caption'])
 def test_plot_does_not_silently_clip_raw_values(self):
  with self.assertRaisesRegex(ValueError,'clip'):plots.draw([{'x':1,'y':5},{'x':2,'y':9}],{'kind':'scatter','x':'x','y':'y','ylim':[0,6]},self.p)
 def test_explicit_clipped_plot_records_rows(self):
  r=plots.draw([{'x':1,'y':5},{'x':2,'y':9}],{'kind':'scatter','x':'x','y':'y','ylim':[0,6],'allow_clipping':True},self.p);self.assertEqual(r['explicitly_clipped_source_rows'],[2])
 def test_mean_ci_is_not_clipped_even_when_raw_values_fit(self):
  with self.assertRaisesRegex(ValueError,'uncertainty intervals'):plots.draw([{'g':'A','y':1},{'g':'A','y':3}],{'kind':'group_mean','x':'g','y':'y','error':'ci95','ylim':[0,4]},self.p)
 def svg(self,text):
  p=self.p/'source.svg';p.write_text(text,encoding='utf-8');return p
 def test_series_css_and_per_file_maps_preserve_geometry(self):
  p=self.svg('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 60"><style>.old { fill:red }</style><path id="p" class="old" d="M1 1L30 30" fill="red"/></svg>')
  r=ft.style_series([p],{'by_file':{'source.svg':{'p':{'fill':'#0072B2'}}}},self.p/'out')
  from xml.etree import ElementTree as E
  node=next(n for n in E.parse(self.p/'out/source.svg').getroot().iter() if n.get('id')=='p');self.assertIn('fill:#0072B2',node.get('style'));self.assertEqual(node.get('d'),'M1 1L30 30');self.assertTrue(r['files'][0]['non_style_content_unchanged'])
 def test_series_wrong_specific_id_is_rejected(self):
  p=self.svg('<svg xmlns="http://www.w3.org/2000/svg"><path id="p"/></svg>')
  with self.assertRaisesRegex(ValueError,'absent IDs'):ft.style_series([p],{'by_file':{'source.svg':{'q':{'fill':'blue'}}}},self.p/'out')
 def test_label_font_missing_glyph_is_not_called_fitted(self):
  with self.assertRaisesRegex(ValueError,'glyph'):ft.fit_text('测试汉字',200,60,font_family='DejaVu Sans')
 def test_all_canvas_mask_does_not_certify_unchanged_background(self):
  from PIL import Image
  a=self.p/'a.png';b=self.p/'b.png';Image.new('RGB',(10,10),'white').save(a);Image.new('RGB',(10,10),'red').save(b)
  self.assertIsNone(ft.compare_outside_masks(a,b,[[0,0,10,10]])['pass'])
 def test_export_physical_units_aliases_and_conflicts(self):
  d=normalize_requirements({'file_name':'fig.TIF','dimensions':{'width':3.2,'height':2,'unit':'in'},'resolution_dpi':150,'color_space':'Grayscale','compression':'LZW'})
  self.assertAlmostEqual(d['width_mm'],81.28);self.assertEqual(d['format'],'tiff');self.assertEqual(d['color_mode'],'L');self.assertEqual(d['compression'],'lzw')
  with self.assertRaisesRegex(ValueError,'Conflicting'):normalize_requirements({'file_name':'f.pdf','dpi':300,'resolution_dpi':600})
 def test_actual_export_uses_source_sibling_module_and_reopens_pdf(self):
  (self.p/'local_values.py').write_text('VALUES=[1,3,2]\n');script=self.p/'figure.py';script.write_text('import matplotlib.pyplot as plt\nfrom local_values import VALUES\ndef make_figure():\n f,a=plt.subplots();a.plot(VALUES);a.set_xlabel("Time");return f\n')
  before=Path.cwd();r=export({'file_name':'actual.pdf','dimensions':{'width':10,'height':7,'unit':'cm'},'auto_layout':True,'embed_fonts':True,'preserve_vector':True},script,self.p/'out')
  self.assertEqual(Path.cwd(),before);self.assertTrue(r['all_pass'],r['checks']);self.assertAlmostEqual(r['measurements']['width_mm'],100,places=2);self.assertGreater(r['measurements']['drawings'],0)
 def deck(self):
  from pptx import Presentation
  from pptx.chart.data import CategoryChartData
  from pptx.enum.chart import XL_CHART_TYPE
  from pptx.util import Inches
  p=Presentation();s=p.slides.add_slide(p.slide_layouts[5]);s.shapes.title.text='A real editable source';t=s.shapes.add_table(2,2,Inches(1),Inches(1.5),Inches(3),Inches(1.5));t.table.cell(0,0).text='Before';data=CategoryChartData();data.categories=['A','B'];data.add_series('Value',[2,5]);chart=s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED,Inches(4.5),Inches(1.5),Inches(4),Inches(3),data);a=self.p/'before.pptx';p.save(a);return a,t.shape_id,chart.shape_id
 def test_native_chart_and_table_edits_are_reopened_and_editable(self):
  from pptx import Presentation
  a,tid,cid=self.deck();out=self.p/'edited.pptx'
  st.edit(a,[{'slide':1,'shape_id':tid,'action':'table_cells','cells':[{'row':0,'column':0,'expected_before':'Before','text':'After'}]},{'slide':1,'shape_id':cid,'action':'chart_data','categories':['A','B'],'series':[{'name':'Value','values':[3,7]}]}],out)
  p=Presentation(out);table=next(x for x in p.slides[0].shapes if x.has_table);chart=next(x for x in p.slides[0].shapes if x.has_chart);self.assertEqual(table.table.cell(0,0).text,'After');self.assertEqual(list(chart.chart.series[0].values),[3.0,7.0]);self.assertEqual(chart.chart.plots[0].categories[0].label,'A')
 def test_slide_plan_rejects_wrong_count_or_missing_narrative_role(self):
  from pptx import Presentation
  t=self.p/'template.pptx';Presentation().save(t)
  with self.assertRaisesRegex(ValueError,'exact_slides'):st.build({'template':str(t),'exact_slides':2,'slides':[{}]},self.p/'out.pptx')
  with self.assertRaisesRegex(ValueError,'narrative roles'):st.build({'template':str(t),'required_roles':['limitations'],'slides':[]},self.p/'out.pptx')
 def test_template_footer_inherits_actual_target_and_preserves_body(self):
  from pptx import Presentation
  a,_,_=self.deck();target=Presentation();layout=target.slide_layouts[5];footer=next(p for p in layout.placeholders if str(p.placeholder_format.type).startswith('FOOTER'));footer.text='Target Institute | source-linked research';template=self.p/'template.pptx';target.save(template);out=self.p/'adapted.pptx'
  r=st.adapt(a,template,{'layout':5,'apply_template_rules':True,'preserve_template_furniture':True},out);p=Presentation(out);self.assertTrue(any(x.has_text_frame and x.text==footer.text for x in p.slides[0].shapes));self.assertTrue(any(x.has_chart for x in p.slides[0].shapes));self.assertIn(footer.placeholder_format.idx,r['mapping'][0]['adopted_target_furniture_indices'])

if __name__=='__main__':unittest.main()
