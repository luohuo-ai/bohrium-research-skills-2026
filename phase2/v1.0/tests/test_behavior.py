import copy,csv,hashlib,json,math,os,sqlite3,sys,tempfile,unittest,zipfile
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'common'))
import data_tools as dt,plot_tools as pt,figure_tools as ft,slide_tools as st,export_artwork as ea,runtime_tools as rt,pipeline_tools as pipe,source_tools as source

class Behavior(unittest.TestCase):
    def setUp(self):
        (R/'test-output').mkdir(exist_ok=True);self.tmp=tempfile.TemporaryDirectory(dir=R/'test-output');self.p=Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def csv(self,rows,name='data.csv'):
        p=self.p/name;dt.write_table(p,rows);return p
    def template(self,name='template.pptx',width=10):
        from pptx import Presentation
        from pptx.util import Inches
        p=Presentation();p.slide_width=Inches(width);p.slide_height=Inches(7.5);out=self.p/name;p.save(out);return out
    def plan(self,template):return {'template':str(template),'max_slides':3,'slides':[{'layout':1,'title':'Measured response with uncertainty','bullets':['Two conditions compared on the same scale'],'notes':'Synthetic demonstration; these values are not research claims.','sources':[{'file':'synthetic.md','line':1}],'tables':[{'box':[4,2,5,1.5],'cells':[['Condition','Response'],['A','12'],['B','18']]}],'charts':[{'box':[.8,3,3,2],'categories':['A','B'],'series':[{'name':'Synthetic response','values':[12,18]}]}]}]}
    def figure(self):
        p=self.p/'figure.py';p.write_text("import matplotlib.pyplot as plt\ndef make_figure():\n f,a=plt.subplots(layout='constrained');a.plot([0,1,2],[1,3,2],label='response');a.set_xlabel('Time (s)');a.set_ylabel('Response (a.u.)');a.legend();return f\n",encoding='utf-8');return p
    def test_decimal_conversion_and_zero(self):
        rows,report=dt.clean([{'id':'a','x':'1000'},{'id':'b','x':'0'},{'id':'c','x':'-999'}],{'columns':{'x':{'type':'number','factor':'.001','missing_tokens':['-999']}},'required_columns':['id','x']})
        self.assertEqual([r['x'] for r in rows],['1.000','0.000',None]);self.assertEqual(report['fields']['x']['missing_after'],1)
    def test_censored_value_is_not_imputed(self):
        rows,d=dt.clean([{'x':'<0.01'}],{'columns':{'x':{'type':'number'}}});self.assertEqual(rows[0]['x'],'<0.01');self.assertFalse(d['imputation_performed'])
    def test_metric_specific_unit_rules(self):
        rows,d=dt.clean([{'metric':'a','value':'1000'},{'metric':'b','value':'1000'}],{'columns':{'value':{'type':'number','metric_column':'metric','by_metric':{'a':{'factor':'.001'},'b':{'factor':'1'}}}}})
        self.assertEqual([r['value'] for r in rows],['1.000','1000'])
    def test_missing_required_field_in_later_row(self):
        with self.assertRaises(ValueError):dt.clean([{'id':'a','x':'1'},{'id':'b'}],{'required_columns':['x']})
    def test_deduplicate_requires_real_keys(self):
        with self.assertRaises(ValueError):dt.clean([{'id':''},{'id':''}],{'deduplicate':{'keys':['id'],'action':'keep_first'}})
    def test_duplicate_lineage_reconciles(self):
        r,d=dt.clean([{'id':'a','x':'1'},{'id':'a','x':'2'},{'id':'b','x':'3'}],{'deduplicate':{'keys':['id'],'action':'keep_last'}})
        self.assertEqual(r,[{'id':'a','x':'2'},{'id':'b','x':'3'}]);self.assertEqual(d['removed_rows'],[1])
    def test_sqlite_readonly_and_parameterized(self):
        p=self.p/'data.sqlite'
        with sqlite3.connect(p) as c:c.execute('create table samples(id text, value real)');c.execute('insert into samples values(?,?)',('A',2.5))
        c.close()
        self.assertEqual(dt.read_table(p,query='select value from samples where id=?',parameters=['A']),[{'value':2.5}])
        with self.assertRaises(sqlite3.OperationalError):dt.read_table(p,query='delete from samples')
    def test_csv_duplicate_headers_refused(self):
        p=self.p/'bad.csv';p.write_text('x,x\n1,2\n')
        with self.assertRaises(ValueError):dt.read_table(p)
    def test_welch_arithmetic(self):
        r=dt.compare([1,2,3],[4,5,6]);self.assertAlmostEqual(r['mean_difference'],-3);self.assertAlmostEqual(r['t'],-3/math.sqrt(2/3));self.assertEqual(r['df'],4.)
        self.assertLess(r['ci'][0],-3);self.assertGreater(r['ci'][1],-3)
    def test_holm_known_family(self):self.assertEqual(dt.holm([.03,.01,.2]),[.06,.03,.2])
    def test_paired_alignment_invariant_to_row_order(self):
        rows=[{'id':str(i),'g':'a','x':x} for i,x in enumerate([1,3,8])]+[{'id':str(i),'g':'b','x':x} for i,x in enumerate([2,5,11])]
        cfg={'inference':[{'kind':'group_compare','value':'x','group':'g','groups':['a','b'],'method':'paired','subject_key':'id'}]}
        a=dt.analyze(rows,cfg)['inference'][0]['result'];b=dt.analyze(rows[:3]+list(reversed(rows[3:])),cfg)['inference'][0]['result'];self.assertEqual(a,b)
    def test_paired_without_ids_refused(self):
        with self.assertRaises(ValueError):dt.analyze([{'g':'a','x':1},{'g':'a','x':2},{'g':'b','x':2},{'g':'b','x':4}],{'inference':[{'kind':'group_compare','value':'x','group':'g','groups':['a','b'],'method':'paired'}]})
    def test_paired_duplicate_subject_refused(self):
        rows=[{'g':g,'id':'same','x':v} for g in ['a','b'] for v in [1,2,3]]
        with self.assertRaises(ValueError):dt.analyze(rows,{'inference':[{'kind':'group_compare','value':'x','group':'g','groups':['a','b'],'method':'paired','subject_key':'id'}]})
    def test_aggregate_population_inference_refused(self):
        with self.assertRaises(ValueError):dt.analyze([],{'data_level':'published_aggregate','inference':[{'kind':'anything'}]})
    def test_unknown_group_method_refused(self):
        rows=[{'g':g,'x':x} for g in ['a','b','c'] for x in [1,2,3]]
        with self.assertRaises(ValueError):dt.analyze(rows,{'inference':[{'kind':'group_compare','value':'x','group':'g','groups':['a','b','c'],'method':'made_up'}]})
    def test_unknown_correlation_method_refused(self):
        with self.assertRaises(ValueError):dt.analyze([{'x':x,'y':x*x} for x in range(5)],{'inference':[{'kind':'correlation','x':'x','y':'y','method':'made_up'}]})
    def test_zero_variance_refused(self):
        with self.assertRaises(ValueError):dt.compare([1,1,1],[2,2,2])
    def test_plot_category_omission_refused(self):
        with self.assertRaises(ValueError):pt.draw([{'g':g,'x':x} for g in ['a','b'] for x in [1,2,3]],{'kind':'box','x':'g','y':'x','order':['a']},self.p)
    def test_log_interval_not_silently_clipped(self):
        with self.assertRaises(ValueError):pt.draw([{'g':'a','x':x} for x in [.01,.02,5]],{'kind':'group_mean','x':'g','y':'x','error':'ci95','yscale':'log'},self.p)
    def test_actual_plot_exports_and_ledger(self):
        rows=[{'g':g,'x':x} for g in ['a','b'] for x in [1,2,3]]
        d=pt.draw(rows,{'kind':'group_mean','x':'g','y':'x','error':'ci95','name':'test','width_mm':100,'height_mm':75},self.p)
        self.assertEqual(len(d['files']),3);self.assertEqual(len(dt.read_table(self.p/'test-plotted-data.csv')),6)
        import fitz
        with fitz.open(self.p/'test.pdf') as doc:self.assertAlmostEqual(doc[0].rect.width/72*25.4,100,places=2)
    def test_series_duplicate_filenames_refused(self):
        a=self.p/'a';b=self.p/'b';a.mkdir();b.mkdir()
        for p in [a,b]:(p/'panel.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"><rect id="a"/></svg>')
        with self.assertRaises(ValueError):ft.style_series([a/'panel.svg',b/'panel.svg'],{'objects':{'a':{'fill':'red'}}},self.p/'out')
    def test_series_preserves_structure(self):
        p=self.p/'one.svg';p.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="200"><rect id="a" x="10" y="10" width="20" height="20"/><path id="link" d="M 10 10 L 50 50"/><text id="t">ABC</text></svg>')
        d=ft.style_series([p],{'objects':{'a':{'fill':'#0072B2'}}},self.p/'out');self.assertEqual(d['files'][0]['element_count'],4)
        self.assertIn('M 10 10 L 50 50',(self.p/'out/one.svg').read_text())
    def test_exact_label_and_transform_coordinates(self):
        p=self.p/'before.svg';p.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="150"><rect id="protected" x="10" y="100" width="20" height="20"/><g transform="translate(120 20)"><text id="label" transform="scale(2)" x="0" y="10">old</text></g></svg>')
        out=self.p/'after.svg';d=ft.labels(p,{'language':'en','labels':[{'id':'label','en':'Value (mg/L)','box':[20,20,180,45]}]},out)
        self.assertTrue(d['non_target_svg_xml_unchanged']);self.assertTrue(d['labels'][0]['exact_nonwhitespace_match'])
        import fitz
        with fitz.open(out) as doc:pdf=doc.convert_to_pdf()
        with fitz.open('pdf',pdf) as doc:
            blocks=doc[0].get_text('blocks');self.assertTrue(blocks);self.assertLess(blocks[0][0],30);self.assertGreater(blocks[0][0],10)
    def test_inplace_labels_refused(self):
        p=self.p/'x.svg';p.write_text('<svg/>')
        with self.assertRaises(ValueError):ft.labels(p,{},p)
    def test_outside_pixel_change_detected(self):
        from PIL import Image
        a=self.p/'a.png';b=self.p/'b.png';im=Image.new('RGB',(20,20),'white');im.save(a);im.putpixel((15,15),(0,0,0));im.save(b)
        self.assertFalse(ft.compare_outside_masks(a,b,[[0,0,5,5]])['pass'])
    def test_tiff_measured_report_serializable(self):
        d=ea.export({'file_name':'figure.tiff','width_mm':100,'height_mm':75,'dpi':150,'compression':'lzw','color_mode':'CMYK'},self.figure(),self.p/'export');json.dumps(d,allow_nan=False)
        self.assertTrue((self.p/'export/preflight.json').is_file());self.assertTrue(d['checks']['dpi']['pass']);self.assertEqual(d['measurements']['mode'],'CMYK')
        json.dumps(rt.file_info(self.p/'export/figure.tiff'),allow_nan=False)
    def test_pdf_measured_report_serializable(self):
        d=ea.export({'file_name':'figure.pdf','width_mm':100,'height_mm':75,'font_family':'DejaVu Sans','min_linewidth_pt':.8,'preserve_vector':True},self.figure(),self.p/'export');json.dumps(d,allow_nan=False)
        self.assertTrue(d['checks']['minimum_linewidth_pt']['pass']);self.assertTrue(d['checks']['font_embedding']['pass']);self.assertTrue(d['checks']['width_mm']['pass'])
    def test_impossible_file_size_reported_false(self):
        d=ea.export({'file_name':'f.tiff','width_mm':100,'height_mm':75,'max_file_size_bytes':1},self.figure(),self.p/'export');self.assertFalse(d['all_pass']);self.assertFalse(d['checks']['file_size_bytes']['pass'])
    def test_rgb_tiff_does_not_claim_alpha(self):
        d=ea.export({'file_name':'f.tiff','width_mm':100,'height_mm':75,'transparent':True,'color_mode':'RGB'},self.figure(),self.p/'export');self.assertFalse(d['checks']['transparency']['pass'])
    def test_ppt_template_build_editability_and_notes(self):
        t=self.template();out=self.p/'built.pptx';st.build(self.plan(t),out);inv=st.inventory(out)
        self.assertTrue(any(x['has_chart'] for x in inv['slides'][0]['shapes']));self.assertTrue(any(x['has_table'] for x in inv['slides'][0]['shapes']));self.assertIn('Synthetic demonstration',inv['slides'][0]['notes'])
        with zipfile.ZipFile(out) as z:self.assertTrue(any(x.startswith('ppt/embeddings/') for x in z.namelist()))
    def test_ppt_small_paragraph_font_detected(self):
        t=self.template();plan=self.plan(t);plan['slides'][0]['title_size']=8;out=self.p/'small.pptx';st.build(plan,out)
        self.assertTrue(any(x['kind']=='small_paragraph_font' for x in st.preflight(out,{'min_font_size':10})['issues']))
    def test_ppt_table_grid_and_paragraph_scaled(self):
        from pptx import Presentation
        source=self.p/'source.pptx';st.build(self.plan(self.template('wide.pptx',13.333)),source);out=self.p/'adapted.pptx';st.adapt(source,self.template('narrow.pptx',10),{'layout':1,'min_font_size':10},out)
        prs=Presentation(out);slide=prs.slides[0];table=next(s for s in slide.shapes if s.has_table)
        self.assertLess(abs(sum(c.width for c in table.table.columns)-table.width),20)
        title=next(s for s in slide.shapes if s.has_text_frame and s.text=='Measured response with uncertainty');self.assertAlmostEqual(title.text_frame.paragraphs[0].font.size.pt,21,places=1)
        self.assertEqual([c.text for row in table.table.rows for c in row.cells],['Condition','Response','A','12','B','18'])
        self.assertAlmostEqual(table.table.cell(1,0).text_frame.paragraphs[0].font.size.pt,13.5,places=1)
    def test_ppt_edit_preserves_other_slide(self):
        t=self.template();plan=self.plan(t);plan['slides'].append(copy.deepcopy(plan['slides'][0]));before=self.p/'before.pptx';after=self.p/'after.pptx';st.build(plan,before)
        inv=st.inventory(before);key=next(s['id'] for s in inv['slides'][0]['shapes'] if s['text']=='Measured response with uncertainty')
        st.edit(before,[{'slide':1,'shape_id':key,'action':'replace_text','expected_before':'Measured response with uncertainty','text':'Revised, same evidence'}],after)
        self.assertEqual(st.inventory(before)['slides'][1],st.inventory(after)['slides'][1])
    def test_wrong_source_revision_refused(self):
        t=self.template();out=self.p/'before.pptx';st.build(self.plan(t),out);key=st.inventory(out)['slides'][0]['shapes'][0]['id']
        with self.assertRaises(ValueError):st.edit(out,[{'slide':1,'shape_id':key,'action':'replace_text','expected_before':'WRONG','text':'x'}],self.p/'bad.pptx')
    def test_pipeline_resume_and_tamper_invalidation(self):
        script=self.p/'make.py';inp=self.p/'input.txt';inp.write_text('one');script.write_text("from pathlib import Path\nPath('output.txt').write_text(Path('input.txt').read_text())\n")
        plan={'stages':[{'id':'make','command':['$PYTHON',str(script)],'inputs':['make.py','input.txt'],'outputs':['output.txt']}]}
        self.assertFalse(pipe.run(plan,self.p)['stages']['make']['cache_hit']);self.assertTrue(pipe.run(plan,self.p)['stages']['make']['cache_hit'])
        inp.write_text('two');self.assertFalse(pipe.run(plan,self.p)['stages']['make']['cache_hit']);self.assertEqual((self.p/'output.txt').read_text(),'two')
        (self.p/'output.txt').write_text('tampered');self.assertFalse(pipe.run(plan,self.p)['stages']['make']['cache_hit'])
    def test_pipeline_zero_exit_missing_output_is_failure(self):
        r=pipe.run({'stages':[{'id':'bad','command':['$PYTHON','-c','print(123)'],'outputs':['missing.json']},{'id':'later','depends_on':['bad'],'command':['$PYTHON','-c','print(456)']}]},self.p)
        self.assertEqual(r['status'],'failed');self.assertNotIn('later',r['stages'])
    def test_pipeline_cycle_refused(self):
        with self.assertRaises(ValueError):pipe.run({'stages':[{'id':'a','depends_on':['b'],'command':[]},{'id':'b','depends_on':['a'],'command':[]}]},self.p)
    def test_source_pdf_actual_locator_and_crop(self):
        import fitz
        p=self.p/'paper.pdf';doc=fitz.open();page=doc.new_page();page.insert_text((30,40),'Synthetic source claim with number 12.');doc.save(p);doc.close();d=source.extract(p)
        self.assertIn('12',d['segments'][0]['text']);self.assertEqual(d['segments'][0]['page'],1);source.crop(p,1,[20,20,250,70],self.p/'crop.png');self.assertTrue((self.p/'crop.png').is_file())
    def test_case_id_type_and_missing_result_field(self):
        c=self.p/'case.json';r=self.p/'result.json';rt.save(c,{'case_id':1,'output_contract':['case_id','artifacts']});rt.save(r,{'case_id':'1'})
        d=rt.check_result(c,r);self.assertFalse(d['structural_pass']);self.assertEqual(len(d['errors']),2)
    def test_png_renamed_pdf_not_accepted(self):
        from PIL import Image
        p=self.p/'fake.pdf';Image.new('RGB',(20,20),'white').save(p,format='PNG')
        with self.assertRaises(ValueError):rt.file_info(p)

if __name__=='__main__':unittest.main()
