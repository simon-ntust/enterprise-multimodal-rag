import sqlite3
import tempfile
from pathlib import Path
import pandas as pd
from docx import Document
from pptx import Presentation

from src.ingestion.pipeline import IngestionPipeline
from src.llm.synthesizer import answer_from_chunks, answer_from_sql
from src.models import UserContext
from src.retrieval.hybrid_index import HybridIndex
from src.retrieval.sql_engine import SafeSQLEngine
from src.retrieval.text_to_sql import run_text_to_sql
from src.router.query_router import QueryRoute, route_query


def ask_chatbot(question: str, user: UserContext, pipeline: IngestionPipeline, index: HybridIndex, sql_engine: SafeSQLEngine) -> str:
    route = route_query(question)
    if route == QueryRoute.TABULAR_SQL:
        try:
            sql, rows = run_text_to_sql(
                question,
                list(pipeline.table_schemas.values()),
                sql_engine,
                user,
            )
            print(f"  [Auto-SQL]: {sql}")
            return answer_from_sql(question, sql, rows)
        except PermissionError as exc:
            return f"Access denied: {exc}"
    else:
        hits = index.search(question, user, top_k=3)
        return answer_from_chunks(question, [c for c, _ in hits])


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)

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

    conn = sqlite3.connect(":memory:")
    pipeline = IngestionPipeline(conn)
    index = HybridIndex()
    index.add_chunks(pipeline.ingest_file(docx_path, "eng", ["public"]))
    index.add_chunks(pipeline.ingest_file(pptx_path, "marketing", ["marketing"]))
    index.add_chunks(pipeline.ingest_file(xlsx_path, "hr", ["hr", "finance"]))

    sql_engine = SafeSQLEngine(conn)
    alice = UserContext(user_id="alice", department="marketing", roles=["marketing"])
    bob = UserContext(user_id="bob", department="hr", roles=["hr"])

    print("=== 1. Alice (Marketing) asks about Q3 Launch (RAG) ===")
    print(ask_chatbot("What is the target for the Q3 Taiwan Launch?", alice, pipeline, index, sql_engine))

    print("\n=== 2. Alice (Marketing) asks about Average Salary (RBAC Block) ===")
    print(ask_chatbot("What is the average salary?", alice, pipeline, index, sql_engine))

    print("\n=== 3. Bob (HR) asks about Average Salary (Auto Text-to-SQL) ===")
    print(ask_chatbot("What is the average salary?", bob, pipeline, index, sql_engine))