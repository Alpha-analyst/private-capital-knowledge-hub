# library/

Put your own downloaded copies of the reports here, named with their library id first,
for example `PC001_bain-global-pe-report-2026.pdf`. This folder is git-ignored because the
reports are copyrighted. Then search them page by page:

    PYTHONPATH=src python -m hub ask "What was buyout exit value in 2025?" --pdfs library/
