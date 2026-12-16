# External resume fixtures

Add fake-data resumes made outside the builder (Canva PDF, Word template .docx, Google Docs .docx/.pdf) plus `labels.yaml`:

```yaml
canva-two-column.pdf: {columns: 2, page_size: letter, family: sans}
```

Tests skip until files exist. Use invented people and @example.com only.
