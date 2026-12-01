# Optional helper interfaces

These files are actual executable helpers. They transform supplied content; they do not generate scientific conclusions or call a model/API. Use only tools relevant to the actual case. All JSON paths below are intermediates under /app/work; the final case contract stays authoritative.

## Editable artifacts and DOCX source cells

`python3 scripts/artifact_tools.py docx --input draft.json --out draft.docx` takes `{title,blocks:[{heading:...},{text:...},{table:[[cell,...],...]}]}` and creates a new editable OOXML document. It does not preserve an existing template or complex Office equations automatically. `extract --input source.docx --out docx-source.json` returns actual paragraph/table cell text, row/column spans, hash and OOXML locators. Headers/footers/text boxes/nested tables require separate inspection. `render --input draft.docx --out preview-dir` invokes actual LibreOffice if installed; a missing tool cannot be called a rendered preview.

## Evidence matrices

`notes --input notes.json --out coverage.json`: `{notes:[{id,field,claim,evidence_ids,status}],required_fields:[...]}`. Nonreported/conflicting/unassessable statuses represent actual scoped searches, not a license to leave the task unfinished. `claims --input claims.json --out matrix.json`: `{claims:[{id,kind,text,evidence_ids,comparison_ids}], evidence:[{id,source_id,locator,quote}]}`. Run research_tools check-evidence against original files separately; these matrices do not check quote existence/entailment themselves.

`parameters --sources actual.json actual.log --out parameters.json` reads actual JSON/TOML/YAML or narrow line-based key:value/key=value config/logs. It emits literal key/value provenance, file hashes, JSON pointers/line locators and conflicts. It does not infer aliases, run identity or authoritative precedence; it never executes source scripts or supplies missing defaults.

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
