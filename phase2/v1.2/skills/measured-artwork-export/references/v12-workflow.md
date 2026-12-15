# Run the actual supplied figure script and measure TIFF/PDF/EPS delivery

Read the actual technical JSON and the supplied `make_figure()` script first. Locate file_name, format, physical dimensions/units, DPI, color, compression, fonts, alpha, line widths and size limits. Read the actual resources list and choose installed matplotlib/Pillow/PyMuPDF/pypdf/Ghostscript or declared equivalents. Do not spend the case building a new plotting system.

Invoke the bundled exporter using the exact three positional inputs below. It now accepts explicit dimensions/size width-height-unit (mm/cm/in), resolution_dpi, color_space, font_embedding and common compression/format spellings. Conflicting declarations fail instead of choosing silently. For other actual schema fields, create an explicit canonical workorder with a recorded field map; never silently drop a requirement. The original source script and any sibling modules/data are loaded in the supplied script directory, and caller cwd/sys.path are restored.

Preserve requested canvas size; do not use bbox_inches=tight to change physical dimensions. Use auto_layout only where permitted to repair text margins without changing science. Render vector content natively at required raster DPI; existing raster inputs do not gain recovered detail by interpolation. TIFF color/compression/DPI/dimensions come from reopening the actual TIFF. PDF font/vector/color/geometry checks come from the real PDF. EPS is actually interpreted with Ghostscript before readability/font/color claims. Unsupported transparency or unmeasured raster line widths stay false/null, never fabricated passes.

If an export fails, the CLI writes an honest failed preflight.json before raising. Read the error, repair the actual cause once and rerun; keep useful actual files. Deliver exact named artwork(s), actual previews, preflight.json with required/measured/pass and all_pass, used source/workorder and original-contract result.json. The report does not itself write a universal result wrapper: use the real case output fields. Inspect final edges, glyphs, fonts, lines, colors, alpha, file size and vectors; an all_pass flag is not a substitute for actual files. No external-software compatibility claim without running that software.

```sh
python3 /skills/weekly-skill/scripts/export_artwork.py ACTUAL_REQUIREMENTS.json PROVIDED_FIGURE.py /app/output
```
