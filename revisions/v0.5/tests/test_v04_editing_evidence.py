import importlib.util,json,sys,tempfile,unittest,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'authoring'))
sys.path.append(str(ROOT/'skills/academic-polish/scripts'))
import artifact_tools as artifacts
import editor_tools as editor
import evidence_tools as evidence
import research_tools as research

class EditingEvidenceTests(unittest.TestCase):
    def test_edits_create_real_tracked_docx_and_alignment(self):
        pairs=[{'id':'p1','before':'The results suggests 12 participants.','after':'The results suggest a total of 12 participants.','reason':'subject-verb agreement and clarity','type':'grammar'}]
        with tempfile.TemporaryDirectory() as tmp:
            r=editor.write_edit_bundle(pairs,tmp,'polish')
            self.assertTrue(r['valid'])
            with zipfile.ZipFile(Path(tmp)/'tracked.docx') as z:
                root=ET.fromstring(z.read('word/document.xml'));ns={'w':artifacts.W}
                self.assertTrue(root.findall('.//w:ins',ns));self.assertTrue(root.findall('.//w:del',ns))
                self.assertIn('12 participants',ET.tostring(root,encoding='unicode'))
            self.assertIn('subject-verb agreement',(Path(tmp)/'alignment.csv').read_text(encoding='utf-8-sig'))
    def test_incomplete_duplicate_or_fact_changed_edits_not_valid(self):
        pairs=[{'id':'p1','before':'12 participants','after':'13 participants','reason':'style'}]
        r=editor.review_pairs(pairs,['p1','p2'],'polish')
        self.assertFalse(r['valid']);self.assertEqual(r['missing_ids'],['p2']);self.assertTrue(r['fact_changes'])
        self.assertFalse(editor.review_pairs(pairs*2,['p1'],'polish')['valid'])
    def test_terminology_accepts_alternatives_but_catches_drift(self):
        pairs=[{'id':'a','before':'Attention improves robustness.','after':'注意力改善稳健性。'},{'id':'b','before':'Attention is tested.','after':'关注力受到测试。'}]
        r=editor.glossary_audit(pairs,[{'source':'attention','targets':['注意力']},{'source':'robustness','targets':['稳健性','鲁棒性']}])
        self.assertEqual([x['id'] for x in r['violations']],['b'])
    def test_office_table_preserves_unicode_cell_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'draft.docx';artifacts.write_docx(p,'实验结果',[{'heading':'条件'},{'table':[['组别','n'],['甲','12']]}])
            with zipfile.ZipFile(p) as z:
                xml=z.read('word/document.xml').decode();ET.fromstring(xml)
                self.assertIn('实验结果',xml);self.assertIn('组别',xml);self.assertIn('甲',xml)
            extracted=artifacts.read_docx(p)
            cells=[x for x in extracted['segments'] if x.get('table')]
            self.assertEqual([x['text'] for x in cells],['组别','n','甲','12'])
            self.assertEqual([(x['row'],x['column']) for x in cells],[(1,1),(1,2),(2,1),(2,2)])
            self.assertEqual(len([s for s in research.extract_document(p)['segments'] if s.get('table')]),4)
    def test_notes_coverage_does_not_accept_empty_evidence(self):
        r=evidence.coverage_matrix([{'id':'n1','field':'methods','claim':'Randomized','evidence_ids':[]}],['methods','results'])
        self.assertFalse(r['valid']);self.assertEqual(r['missing_fields'],['results']);self.assertTrue(r['unanchored'])
    def test_claim_matrix_flags_priority_without_comparison(self):
        ev=[{'id':'e1','source_id':'paper1','locator':'p2','quote':'Method A improved accuracy.'}]
        r=evidence.claim_matrix([{'id':'c','kind':'contribution','text':'The first method to improve accuracy.','evidence_ids':['e1']}],ev)
        self.assertTrue(r['review_flags']);self.assertEqual(r['rows'][0]['sources'],['paper1'])
        self.assertFalse(evidence.claim_matrix([{'id':'c','kind':'gap','text':'A gap','evidence_ids':['missing']}],ev)['valid'])
    def test_parameter_matrix_keeps_conflicting_seed_and_json_pointers(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'config.json').write_text(json.dumps({'seed':7,'training':{'lr':0.001}}));(p/'run.log').write_text('seed=11\nsteps=5\n')
            r=evidence.parameter_matrix([p/'config.json',p/'run.log'])
            self.assertEqual(r['conflicts'][0]['key'],'seed');self.assertEqual(r['conflicts'][0]['values'],[7,11])
            self.assertTrue(any(x['locator']=='/training/lr' for x in r['parameters']));self.assertTrue(all(len(x['sha256'])==64 for x in r['sources']))
    def test_draft_matrix_rejects_unknown_or_duplicate_evidence_ids(self):
        ev=[{'id':'same','source_id':'p','locator':'l1','quote':'q'},{'id':'same','source_id':'q','locator':'l2','quote':'z'}]
        self.assertFalse(evidence.claim_matrix([{'id':'c','text':'q','evidence_ids':['same']}],ev)['valid'])
if __name__=='__main__':unittest.main()
