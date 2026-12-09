import sqlite3
import tempfile
from pathlib import Path
import pandas as pd
from docx import Document
from pptx import Presentation

from src.ingestion.pipeline import IngestionPipeline
from src.models import UserContext
from src.retrieval.hybrid_index import HybridIndex
from src.retrieval.sql_engine import SafeSQLEngine
from src.router.query_router import route_query


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)

    # Create sample Word, PPT, and Excel files
    doc = Document()
    doc.add_heading("Engineering Onboarding", level=1)
    doc.add_paragraph("Enable 2FA and connect to Taipei-VPN.")
    docx_path = root / "onboarding.docx"
    doc.save(str(docx_path))

    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = "Q3 Taiwan Launch"
    slide.placeholders[1].text = "Target: 15,000 signups in Taipei and Hsinchu."
    pptx_path = root / "q3_launch.pptx"
    prs.save(str(pptx_path))

    xlsx_path = root / "hr_salaries.xlsx"
    pd.DataFrame([{"role": "Senior Eng", "salary": 180000}, {"role": "Staff Eng", "salary": 240000}]).to_excel(
        xlsx_path, sheet_name="Comp", index=False
    )

    # Ingest with RBAC tags
    conn = sqlite3.connect(":memory:")
    pipeline = IngestionPipeline(conn)
    index = HybridIndex()
    index.add_chunks(pipeline.ingest_file(docx_path, "eng", ["public"]))
    index.add_chunks(pipeline.ingest_file(pptx_path, "marketing", ["marketing"]))
    index.add_chunks(pipeline.ingest_file(xlsx_path, "hr", ["hr", "finance"]))

    sql_engine = SafeSQLEngine(conn)
    alice = UserContext(user_id="alice", department="marketing", roles=["marketing"])
    bob = UserContext(user_id="bob", department="hr", roles=["hr"])

    q1 = "What is the target for the Q3 Taiwan Launch?"
    print("1. Route:", route_query(q1).value)
    for chunk, score in index.search(q1, alice, top_k=1):
        print("   Found:", chunk.source_file, "->", chunk.content.splitlines()[0])

    q2 = "What is the average salary?"
    print("2. Route:", route_query(q2).value)
    try:
        sql_engine.execute_readonly("SELECT AVG(salary) FROM hr_salaries_comp", alice)
    except PermissionError as e:
        print("   Marketing blocked:", e)

    print("3. HR SQL result:", sql_engine.execute_readonly("SELECT AVG(salary) AS avg_sal, COUNT(*) AS cnt FROM hr_salaries_comp", bob))