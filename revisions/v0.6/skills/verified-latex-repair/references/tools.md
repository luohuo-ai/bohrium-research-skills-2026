# Optional helper interfaces

These files are actual executable helpers. They transform supplied content; they do not generate scientific conclusions or call a model/API. Use only tools relevant to the actual case. All JSON paths below are intermediates under /app/work; the final case contract stays authoritative.

## Editable artifacts and DOCX source cells

`python3 scripts/artifact_tools.py docx --input draft.json --out draft.docx` takes `{title,blocks:[{heading:...},{text:...},{table:[[cell,...],...]}]}` and creates a new editable OOXML document. It does not preserve an existing template or complex Office equations automatically. `extract --input source.docx --out docx-source.json` returns actual paragraph/table cell text, row/column spans, hash and OOXML locators. Headers/footers/text boxes/nested tables require separate inspection. `render --input draft.docx --out preview-dir` invokes actual LibreOffice if installed; a missing tool cannot be called a rendered preview.

## Structured source tools

`bibliography --input refs.bib --out records.json` retains common BibTeX metadata and raw entries; unresolved macro expressions remain flagged. `citations --input citation-input.json --out audit.json` expects `{text:actual_manuscript_text,records:parsed_records}`. Numeric citation renumbering/style and source existence require separate actual checks.

`paths --input graph.json --subject ID [--target ID] --max-hops 3 --out queries.json`: graph `{nodes:[{id,...}],edges:[{id,source,target,relation,evidence:[...],conditions:...}]}`. It reports directed simple paths and truncation, with all edge evidence. No causal or transitive inference is certified. `merge --input update.json --out merged.json` expects `{base:graph,addition:{nodes,edges}}`; deltas may reference base IDs, and conflicting stable IDs preserve old objects with an explicit conflict list.

`nanopub --input assertions.json --out index.json`: `{assertions:[{id,subject:IRI,predicate:IRI,object:{iri:IRI} OR {value:literal,language:tag OR datatype:IRI},evidence:[{source:IRI,quote,locator}],conditions:...}]}`. Explicit absolute IRIs or local urn IDs are required. It writes four-graph local TriG, with quote/locator provenance and actual creation time, then parses using RDFLib if present. Local IDs are not public publication/trusty/signature evidence. Check quoted source files separately. Examples are explicitly synthetic.
## TeX-specific commands

`tex_tools.py audit --project copied-project --out audit.json`. Static key/include heuristics handle manual bibitems and project-relative includes but not arbitrary macro semantics. `build --project copied-project --main main.tex --output-dir build --out build.json [--engine xelatex] --timeout 150` creates a fresh source/products directory, disables shell escape/unreviewed latexmkrc, records actual processes, handles generated bibliography metadata and compares auxiliary-file convergence. Missing tools or exhausted total budget return explicit status. Orchestration unit tests with simulated compiler responses are not actual TeX compilation measurements. Render/inspect actual resulting PDF before claiming correct layout.

## Review fixes and source verification

Alignment review checks authoritative expected-ID order, common Chinese/English polarity, numeric comparisons and existing protected facts. Cross-language marker changes still need source-based semantic review.

Priority comparator IDs resolve through optional `comparisons:[{id,scope,evidence_ids}]` alongside claims/evidence. Unknown IDs and missing anchors are errors; arbitrary IDs cannot certify novelty. Check original quotes and semantic entailment separately.

Common BibLaTeX textcite/parencite and multi-cite groups, Unicode Pandoc keys and literal BibTeX # concatenation are supported. Unresolved macros remain raw and flagged. TeX audits inspect reachable main sources and actually declared bibliographies, not unrelated unused .bib records; dynamic names remain unchecked.

Sparse footer text plus a large body image is not complete PDF extraction. Requested OCR uses real discovered tools or remains partial. PDF IDs are page-local and extraction mode/language are recorded. Research_tools evidence checks re-extract referenced OCR pages in the recorded mode; missing recognition reports an unverified image quotation.

## PDF / TeX v0.5 updates

PDF extraction tries pdfplumber then PyMuPDF; glyph geometry is opt-in via --characters. Missing both returns a missing_tool diagnostic. --pages restricts scope explicitly. Rendering can use pypdfium2, PyMuPDF or pdftoppm. OCR still needs actual tesseract plus a language pack. Native glyph data does not interpret formulas.

TeX audit accepts --main ACTUAL.tex and examines that source scope. Build respects explicit --engine, main-file TeX magic and literal reachable Unicode packages/local classes. The report records the chosen engine, real command logs and available file/line errors. No installed compiler means no actual compilation.

## Command locations

All helpers are under `/skills/weekly-skill/scripts`. Invoke via `python3` with the absolute script path. `research_tools.py`: extract/audit-text/audit-edits/check-result/check-evidence. `artifact_tools.py`: docx/extract/render. `pdf_tools.py`: --input/--out plus relevant optional flags. `tex_tools.py`: audit/build. When present, `editor_tools.py`: --mode polish/translation; `evidence_tools.py`: notes/claims/parameters; `knowledge_tools.py`: bibliography/citations/nanopub/paths/merge; `structured_tools.py`: deduplicate/graph-check/graph-query/assertion-check. Check --help only for the tool actually needed. Described intermediate structures are not replacement output contracts.
