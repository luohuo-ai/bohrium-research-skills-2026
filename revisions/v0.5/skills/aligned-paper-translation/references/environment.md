# Environment and dependency notes

## Minimum and installation

The bundled helpers require Python 3.10 or newer (including Path.is_relative_to and runtime union annotations). Plain UTF-8, JSON and DOCX OOXML paths use the standard library. Developments were checked with Windows Python 3.14; a Linux check is recorded separately and is not the official pinned Harness image.

Use the case's environment/resources.yaml and actual pinned tools first. Do not replace the evaluator environment or install a large stack blindly inside its case budget. For local development, use a separate virtual environment:

```sh
python3 -m venv .venv
# Activate the environment using your OS's standard activation command.
python -m pip install -r examples/worked/requirements-demo.txt
python scripts/dependency_probe.py
```

Install only extras relevant to the actual task. PDF geometry: pdfplumber 0.11.11; fallback text-only PDF reading: pypdf 7.1.1. A synthetic PDF generator also uses reportlab 5.1.1. RDF syntax checks in the Nanopublication worked example use rdflib 7.6.0. These are locally tested versions, not a claim that the platform has the same versions.

Sources: https://pypi.org/project/pdfplumber/ , https://pypi.org/project/pypdf/ , https://pypi.org/project/reportlab/ , https://pypi.org/project/rdflib/ . Read the upstream packages' own licenses and dependency specifications before redistribution.

## Probe and fallback

`python3 scripts/dependency_probe.py --require-pdf` requires the geometry parser. `--require-rdf` requires RDFLib. `--require-tex` requires an actually discoverable TeX compiler. The probe reports versions and missing components; it performs no installation, login or paid API call. Select flags only when the case needs those capabilities.

No OCR engine, language pack, TeX distribution, font, Office suite or model service is bundled. Discover actual installed resources. If a required component is unavailable, retain partial output and the exact limitation; missing tools are not successful execution. For TeX, preserve real compiler commands/exit codes and render the actual PDF if produced. For PDF fallback without geometry, do not claim bbox/table/order verification. RDFLib parsing alone is not full Nanopublication standards certification.

## Worked example scope

The scripted synthetic example is a reproducible micro-case with real file outputs and checks. It is not an Agent performance measurement or proof of passing three official cases. Do not copy its results into /app/output for an unrelated official case.

## v0.4 optional capabilities

`artifact_tools.py` uses only Python standard library for actual DOCX creation/extraction and CSV. Its optional DOCX→PDF rendering requires a real `libreoffice`/`soffice` executable; XML validity is not visual layout verification. Python 3.11+ supplies tomllib for TOML parameter extraction; YAML requires PyYAML safe_load. When unavailable, use an actual provided parser or record the limitation.

`pdf_tools.py` tries pdfplumber then PyMuPDF for geometry; actual PNG rendering uses pypdfium2, PyMuPDF or pdftoppm. Optional OCR requires actual tesseract and the relevant installed language pack; no OCR engine/data is bundled. `knowledge_tools.py` exports local TriG with standard library, then checks actual syntax using RDFLib when present. `tex_tools.py` invokes real latexmk/pdflatex/xelatex/lualatex and required bibtex/biber; no TeX distribution or fonts are shipped. All tools inherit actual case permissions and runtime limits.

Primary format references: https://www.w3.org/TR/trig/ ; https://learn.microsoft.com/en-us/office/open-xml/word/how-to-accept-all-revisions-in-a-word-processing-document ; https://ctan.org/pkg/latexmk . No parser/build result proves scientific correctness.

## v0.5 validated fallback

The Windows development check used PyMuPDF 1.28.0 for actual geometry, rendering and rotated-page anchors. Optional installation when case permissions/budget allow: `python3 -m pip install PyMuPDF`; prefer already pinned case tools instead. Primary API/format documentation: https://pymupdf.readthedocs.io/en/latest/page.html and https://ctan.org/pkg/latexmk . No package installation is a mandatory runtime step.

For PyMuPDF reports, bbox uses unrotated PDF points with top-left origin; page metadata includes rotation, display_size and native_to_display, and display_bbox maps to the actual rotated preview. OCR raster coordinates are converted to native coordinates before ordering. Glyph geometry is native extraction, not OCR formula reconstruction.
