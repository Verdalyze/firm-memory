# Parse native Office files, not PDFs

A firm's deliverables are read in their native formats (.pptx, .docx, .xlsx) with Docling plus small XML readers, because review comments, tracked changes, exact shapes and chart data live inside those files and are lost on conversion to PDF. Reducto, a closed-source parser, is used only on the public corpus (SEC filings, which are slide images); inside a firm only if the firm runs it on its own infrastructure. Its cloud service sends documents to subprocessors, and it does not read PowerPoint comments or version history.
