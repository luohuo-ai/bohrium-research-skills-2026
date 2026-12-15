# Preserve the strong label-repair workflow and reject unrenderable glyphs

Read the exact approved before/after strings, target locations, output language and font constraints. Preserve numbers, units, signs, Greek characters, scientific qualifiers and sub/superscripts. A Chinese user prompt is not permission to translate an English-only figure. Do not make extra language versions.

Use the actual case-provided image-editing model for required image edits, passing the original and approved target regions/text while protecting non-target content. Save actual call evidence. For raster correction composite only the approved regions over the unchanged original, retaining antialiasing inside masks; for SVG target exact text IDs and preserve unrelated XML/geometry. Neither an SVG-only edit nor a prompt text proves model execution.

Fit exact text with an approved font and bounded readable size. The helper now inspects the selected real font cmap and rejects missing glyphs instead of reporting a fitted line that renders tofu. Use a covering case font and ensure that family/file is actually available to the final renderer. Measure and inspect final glyphs; font advances alone do not certify visibility or mathematical layout.

Compare approved target versus actual rendered labels, then unrequested XML/pixels. An all-canvas mask now gives pass=null because it provides no non-target preservation evidence. Use tight approved masks that leave real background witness pixels, and inspect nearby arrows/curves. Deliver corrected requested images, editable source where required, label/preservation audit, real previews and honest unresolved issues. This round preserves the prior successful method and adds narrowly scoped safeguards.

```sh
python3 /skills/weekly-skill/scripts/figure_tools.py labels --input ACTUAL.svg --config /app/work/approved-labels.json --output /app/output/corrected.svg
python3 /skills/weekly-skill/scripts/figure_tools.py outside-diff --before ORIGINAL.png --after CORRECTED.png --config /app/work/approved-masks.json --out /app/output/preservation.json
```
