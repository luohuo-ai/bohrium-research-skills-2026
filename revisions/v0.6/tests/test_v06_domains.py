import json,sys,tempfile,unittest,importlib.util,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'authoring'));sys.path.append(str(ROOT/'shared'))
import editor_tools as editor,evidence_tools as evidence,knowledge_tools as knowledge,tex_tools as tex,pdf_tools as pdf

class DomainTests(unittest.TestCase):
    def test_glossary_target_is_a_word_not_substring(self):
        r=editor.glossary_audit([{'id':'a','before':'cell','after':'cellulose'}],[{'source':'cell','targets':['cell']}])
        self.assertFalse(r['valid'])
    def test_explicit_quantities_compare_units_without_guessing_from_prose(self):
        self.assertTrue(editor.quantity_correspondence('0.001','g','1','mg')['equivalent'])
        self.assertFalse(editor.quantity_correspondence('1','mM','1','M')['equivalent'])
        r=editor.quantity_correspondence('3','mg/kg','3','mg')
        self.assertIsNone(r['equivalent']);self.assertEqual(r['status'],'needs_review')
    def test_high_precision_or_extreme_units_do_not_round_to_false_equivalence(self):
        self.assertFalse(editor.quantity_correspondence('1.1234567890123456789012345678901','g','1.1234567890123456789012345678902','g')['equivalent'])
        self.assertEqual(editor.quantity_correspondence('1e999999999','g','1','g')['status'],'needs_review')
        self.assertIsNone(editor.quantity_correspondence('1e-1000100','g','0','g')['equivalent'])
    def test_scoped_absence_and_conflicting_notes_need_documented_evidence(self):
        for note in [{'id':'a','field':'seed','status':'not_reported'}, {'id':'a','field':'seed','status':'conflicting','evidence_ids':['one']}]:
            self.assertFalse(evidence.coverage_matrix([note],['seed'])['valid'])
        r=evidence.coverage_matrix([{'id':'a','field':'seed','status':'not_reported','search_scope':['Methods section and configuration file']}],['seed'])
        self.assertTrue(r['valid'],r)
        self.assertFalse(evidence.coverage_matrix([{'id':'a','field':'seed','status':'conflicting','evidence_ids':'only-one-source'}],['seed'])['valid'])
    def test_duplicate_comparison_ids_cannot_silently_overwrite(self):
        ev=[{'id':'e','source_id':'p','locator':'p1','quote':'A finding'}]
        c=[{'id':'c','scope':'same setting','evidence_ids':['e']},{'id':'c','scope':'different setting','evidence_ids':['e']}]
        r=evidence.claim_matrix([{'id':'x','text':'A comparison','evidence_ids':['e'],'comparison_ids':['c']}],ev,c)
        self.assertFalse(r['valid'])
    def test_cyclic_configuration_reports_a_bounded_diagnostic(self):
        value={};value['self']=value
        try:list(evidence._flatten(value))
        except Exception as exc:self.assertIsInstance(exc,ValueError,'Cycle must be detected before unbounded recursion')
        else:self.fail('Cyclic config was not diagnosed')
    def test_bibtex_percent_does_not_silently_remove_at_entry(self):
        r=knowledge.parse_bibtex('% @article{still_entry,title={Review this}}\n@comment{@article{excluded,title={Ignored}}}\n@article{real,title={Measured 50% increase}}')
        self.assertEqual([x['id'] for x in r['records']],['still_entry','real']);self.assertIn('50%',r['records'][1]['title'])
        self.assertTrue(any('percent' in s.casefold() for s in r['warnings']))
    def test_incoming_graph_query_keeps_actual_edge_orientation(self):
        graph={'nodes':[{'id':'method'},{'id':'dataset'}],'edges':[{'id':'uses','source':'method','target':'dataset','relation':'evaluated_on','evidence':['source:p2']} ]}
        r=knowledge.graph_paths(graph,'dataset','method',direction='incoming')
        self.assertEqual(r['status'],'found');self.assertEqual(r['paths'][0]['node_ids'],['dataset','method']);self.assertEqual(r['paths'][0]['edges'][0]['source'],'method');self.assertEqual(r['paths'][0]['evidence'],['source:p2'])
        self.assertEqual(r['paths'][0]['traversal'][0]['direction'],'reverse')
    def test_graph_unknown_subject_is_distinct_from_no_path(self):
        graph={'nodes':[{'id':'A'}],'edges':[]}
        with self.assertRaises(ValueError):knowledge.graph_paths(graph,'unknown')
    def test_nanopub_rejects_structured_literal_instead_of_python_repr(self):
        with tempfile.TemporaryDirectory() as tmp:
            a={'id':'a','subject':'urn:s','predicate':'urn:p','object':{'value':{'untyped':'structure'}},'evidence':[{'source':'urn:paper','quote':'Actual supplied quote','locator':'p1'}]}
            r=knowledge.build_nanopubs([a],tmp)
            self.assertFalse(r['valid']);self.assertFalse(r['trig_files'])
    def test_nanopub_boolean_uses_valid_lexical_form_and_rejects_ill_typed_literal(self):
        import importlib.util
        if importlib.util.find_spec('rdflib') is None:self.skipTest('Optional RDF parser absent')
        from rdflib import Dataset,Literal
        with tempfile.TemporaryDirectory() as tmp:
            a={'id':'a','subject':'urn:s','predicate':'urn:p','object':{'value':True,'datatype':'http://www.w3.org/2001/XMLSchema#boolean'},'evidence':[{'source':'urn:paper','quote':'True in the synthetic source','locator':'p1'}]}
            result=knowledge.build_nanopubs([a],tmp);self.assertTrue(result['valid']);dataset=Dataset();dataset.parse(result['trig_files'][0],format='trig')
            self.assertFalse(any(isinstance(v,Literal) and getattr(v,'ill_typed',False) for _,_,v,_ in dataset.quads((None,None,None,None))))
            a['object']['value']='not-a-boolean';self.assertFalse(knowledge.build_nanopubs([a],tmp)['valid'])
    def test_cref_multi_label_missing_target_is_not_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'main.tex').write_text(r'\documentclass{article}\label{known}\cref{known,missing}\Cref{another}')
            r=tex.audit_project(p)
            self.assertEqual(r['undefined_references'],['another','missing'])

@unittest.skipUnless(importlib.util.find_spec('fitz') is not None,'Actual PDF fixture dependency unavailable')
class PdfCoverageTests(unittest.TestCase):
    def make(self,folder):
        import fitz
        path=Path(folder)/'two-pages.pdf'
        with fitz.open() as d:
            for text in ['First actual page','Second actual page']:d.new_page().insert_text((30,60),text)
            d.save(path)
        return path,pdf.extract_pdf(path)
    def test_required_last_page_cannot_be_silently_omitted(self):
        with tempfile.TemporaryDirectory() as tmp:
            path,layout=self.make(tmp);layout['pages']=layout['pages'][:1]
            r=pdf.check_layout(path,layout)
            self.assertFalse(r['valid']);self.assertEqual(r['missing_pages'],[2])
    def test_explicit_page_scope_and_source_hash_are_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            path,layout=self.make(tmp);limited=pdf.extract_pdf(path,page_numbers=[2])
            self.assertTrue(pdf.check_layout(path,limited,[2])['valid'])
            layout['sha256']='0'*64
            self.assertFalse(pdf.check_layout(path,layout)['valid'])
    def test_duplicate_segment_ids_are_not_positive_geometry_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            path,layout=self.make(tmp);layout['segments'].append(copy.deepcopy(layout['segments'][0]))
            self.assertFalse(pdf.check_layout(path,layout)['valid'])

if __name__=='__main__':unittest.main()
