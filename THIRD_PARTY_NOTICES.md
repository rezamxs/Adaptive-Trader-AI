# Third-Party Notices

Adaptive Trader AI's own source code is licensed under the [MIT License](LICENSE). The project relies on external packages and fonts that remain under their own licenses.

## Important copyleft and proprietary dependency notices

- **PyMuPDF (`pymupdf` / optional `pymupdf4llm`)** — licensed under **GNU AGPL-3.0** (dual-licensed with Artifex Commercial License). Source: https://github.com/pymupdf/PyMuPDF. PyMuPDF is not vendored in this repository, but if you distribute or expose a network service (such as the FastAPI server) built with PyMuPDF, review AGPL-3.0 obligations or obtain a commercial license from Artifex.
- **MetaTrader5 (`MetaTrader5` optional extra)** — proprietary Windows package distributed by MetaQuotes Ltd under its own license terms; not redistributed in this repository.

## Fonts (loaded externally in the dashboard)

- **Vazirmatn** — Copyright 2015 The Vazirmatn Project Authors (Saber Rastikerdar), licensed under **SIL Open Font License 1.1** (https://github.com/rastikerdar/vazirmatn). Loaded via Google Fonts in `frontend/index.html`; font files are not bundled in this repository.

## Core open-source Python packages

Declared in [`pyproject.toml`](pyproject.toml) and pinned in [`requirements-lock.txt`](requirements-lock.txt):

- **FastAPI** — MIT License
- **Uvicorn** — BSD-3-Clause License
- **Pydantic / pydantic-settings** — MIT License
- **SQLAlchemy / Alembic** — MIT License
- **pandas / NumPy / scikit-learn** — BSD-3-Clause License
- **openpyxl** — MIT License
- **python-dotenv** — BSD-3-Clause License
- **defusedxml** — Python Software Foundation License 2.0 (PSF-2.0)
- **Optional `knowledge` extra:** `python-docx` (MIT), `qdrant-client` (Apache-2.0), `fastembed` (Apache-2.0), `pymupdf4llm` (AGPL-3.0)
- **Development tools:** `pytest` (MIT), `httpx` (BSD-3-Clause), `ruff` (MIT)
