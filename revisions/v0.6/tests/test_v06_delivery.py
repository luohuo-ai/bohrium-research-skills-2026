import importlib.util,json,sys,tempfile,unittest,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'authoring'))
try:import delivery_tools as delivery
except ImportError:delivery=None

class DeliveryTests(unittest.TestCase):
    def setUp(self):self.assertIsNotNone(delivery,'Actual artifact/contract delivery checker is not implemented')
    def case(self):return {'case_id':'synthetic-delivery','output_contract':{'type':'object','required':['case_id','main_result'],'properties':{'case_id':{'type':'string'},'main_result':{'type':'object'}}}}
    def result(self):return {'case_id':'synthetic-delivery','main_result':{}}
    def test_missing_requested_artifact_is_not_a_valid_delivery(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=delivery.check_delivery(self.case(),self.result(),tmp,[{'id':'complete_text','path':'missing.md'}])
            self.assertFalse(r['valid']);self.assertTrue(r['errors'])
    def test_real_artifact_and_original_contract_are_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'paper.md').write_text('Complete synthetic scientific prose. β = 2.5 mg.',encoding='utf-8')
            r=delivery.check_delivery(self.case(),self.result(),p,[{'id':'draft','path':'paper.md'}])
            self.assertTrue(r['valid'],r);self.assertEqual(r['artifacts'][0]['bytes'],(p/'paper.md').stat().st_size)
    def test_empty_requirements_and_empty_file_are_not_positive_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(delivery.check_delivery(self.case(),self.result(),tmp,[])['valid'])
            (Path(tmp)/'empty.md').touch()
            self.assertFalse(delivery.check_delivery(self.case(),self.result(),tmp,[{'id':'draft','path':'empty.md'}])['valid'])
    def test_outside_output_and_duplicate_requirement_ids_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'out').mkdir();(p/'private.txt').write_text('input material')
            r=delivery.check_delivery(self.case(),self.result(),p/'out',[{'id':'x','path':'../private.txt'},{'id':'x','path':'other.txt'}])
            self.assertFalse(r['valid']);self.assertTrue(any('outside' in e for e in r['errors']))
    def test_case_identifier_type_and_value_are_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'draft.txt').write_text('Actual synthetic draft')
            c=self.case();c['case_id']=1;c['output_contract']=['case_id','main_result'];r=self.result();r['case_id']=True
            self.assertFalse(delivery.check_delivery(c,r,p,[{'id':'draft','path':'draft.txt'}])['valid'])
    def test_json_nan_and_fake_docx_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'result-data.json').write_text('{"value":NaN}')
            with zipfile.ZipFile(p/'fake.docx','w') as z:z.writestr('note.txt','Not an Office document')
            for name in ['result-data.json','fake.docx']:
                with self.subTest(name=name):self.assertFalse(delivery.check_delivery(self.case(),self.result(),p,[{'id':'artifact','path':name}])['valid'])
    def test_real_source_archive_is_not_misread_as_utf8_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            with zipfile.ZipFile(p/'source.zip','w') as z:z.writestr('main.tex',r'\documentclass{article}\begin{document}Actual synthetic source\end{document}')
            self.assertTrue(delivery.check_delivery(self.case(),self.result(),p,[{'id':'source','path':'source.zip'}])['valid'])
    def test_actual_pdf_is_parsed_and_fake_pdf_is_rejected(self):
        if importlib.util.find_spec('fitz') is None:self.skipTest('PyMuPDF fixture dependency absent')
        import fitz
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            with fitz.open() as doc:
                doc.new_page().insert_text((50,80),'Synthetic scientific result');doc.save(p/'good.pdf')
            (p/'bad.pdf').write_bytes(b'%PDF-fake-header-only')
            self.assertTrue(delivery.check_delivery(self.case(),self.result(),p,[{'id':'pdf','path':'good.pdf'}])['valid'])
            self.assertFalse(delivery.check_delivery(self.case(),self.result(),p,[{'id':'pdf','path':'bad.pdf'}])['valid'])
    def test_autodetected_image_is_not_accepted_as_pdf_or_wrong_image_format(self):
        if importlib.util.find_spec('fitz') is None:self.skipTest('Actual PDF fixture dependency absent')
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);Image.new('RGB',(20,20),'white').save(p/'image.pdf',format='PNG');Image.new('RGB',(20,20),'white').save(p/'jpeg.png',format='JPEG')
            for name in ['image.pdf','jpeg.png']:
                self.assertFalse(delivery.check_delivery(self.case(),self.result(),p,[{'id':'preview','path':name}])['valid'])
    def test_svg_requires_an_actual_svg_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'wrong.svg').write_text('<not_an_svg/>')
            self.assertFalse(delivery.check_delivery(self.case(),self.result(),p,[{'id':'figure','path':'wrong.svg'}])['valid'])
    def test_optional_missing_preview_is_visible_without_becoming_mandatory(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'draft.md').write_text('Supported draft')
            r=delivery.check_delivery(self.case(),self.result(),p,[{'id':'draft','path':'draft.md'},{'id':'optional_preview','path':'preview.pdf','required':False}])
            self.assertTrue(r['valid'],r);self.assertTrue(r['warnings'])
    def test_descriptive_contract_is_not_claimed_fully_validated(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'draft.md').write_text('Supported draft');case=self.case();case['output_contract']={'main_result':'Complete source-grounded manuscript'}
            r=delivery.check_delivery(case,self.result(),p,[{'id':'draft','path':'draft.md'}])
            self.assertFalse(r['valid']);self.assertEqual(r['status'],'needs_review');self.assertTrue(r['unchecked'])

if __name__=='__main__':unittest.main()
