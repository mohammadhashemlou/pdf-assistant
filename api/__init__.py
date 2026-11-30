"""HTTP layer for the PDF assistant.

The Streamlit app talks to `rag.pipeline` in-process. This package exposes the
same pipeline over HTTP so the React frontend (or anything else) can use it
without embedding Python.
"""
