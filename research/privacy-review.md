# Private review before research publication

No PDF has passed this gate yet. Perform the review in a private workspace.

1. Establish provenance, authorship, consent, and redistribution rights.
2. Inspect every page visually and extract searchable text, including OCR where
   needed. Check attachments, comments, forms, scripts, layers, and embedded files.
3. Inspect metadata for author identity, private paths, account IDs, location,
   hidden text, document history, and access-bearing links.
4. Remove credentials, session tokens, private correspondence, personal details,
   identifiers, restricted SDK/firmware extracts, and confidential material.
5. Apply irreversible redaction; flattening or drawing a black rectangle alone
   is not sufficient. Sanitize metadata and embedded objects.
6. Re-extract text and inspect rendered pages and embedded content after redaction.
   Confirm sensitive content cannot be recovered and the document remains useful.
7. Record hashes of original and sanitized versions, reviewer/date, rights basis,
   redaction categories, and approve/withhold decision without logging secrets.
8. Publish only the approved sanitized copy. Never commit private originals and
   then delete them; Git history retains them.

If rights, privacy, or provenance remain unclear, withhold the document and
record the missing decision. Do not reconstruct the seven originals from memory.
