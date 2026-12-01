# 参考文献与引用管理 task workflow

1. Read the actual manuscript, reference records and target citation style. Preserve a copy and the original keys/order. If records must be assembled from supplied sources, collect only metadata actually present; missing DOI/pages/year must remain unresolved rather than invented.
2. Reconcile identities conservatively. Same DOI plus conflicting title/author/year is a conflict; similar titles or preprint/published versions are not automatically duplicates. Record each merge/retain decision. Use the supplied bibliography parser or optional knowledge_tools bibliography for actual BibTeX.
3. Fix the actual manuscript and bibliography together. Keep a stable old→canonical→display mapping. For numbered styles follow the required ordering across text, tables, captions, footnotes and appendix; do not globally replace all bracketed numbers. For author-date styles check author/year and same-year suffixes; for LaTeX retain stable citation keys.
4. Check citation→reference and reference→citation consistency, missing/duplicate keys, metadata/style and the source support for substantive claims. knowledge_tools citations checks keys, not source existence or style compliance. Deliver the corrected editable bibliography/manuscript plus mapping and unresolved issues, not just a diagnostic list.

The actual case and output contract control the deliverables. Optional helper schemas: [tools](tools.md).
