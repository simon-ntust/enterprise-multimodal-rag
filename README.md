# Enterprise Multimodal RAG Chatbot

> **Inspired by a real AI Engineer System Design interview question:**
> *"Suppose a large enterprise gives you over 200,000 disorganized files scattered across different departments—including PDFs (with embedded images and tables), Word documents, Excel spreadsheets, and PowerPoint slides. Design a complete framework and system so employees can use a chatbot to query all of this data."*

---

## 1. First-Principles Architecture

### Why 200,000+ Documents Do Not Belong in Agent Memory
- **Agent Memory** (episodic, semantic, procedural) is for **stateful, personalized context**: conversation history, user preferences (e.g., *"responds in Traditional Chinese"*), and learned workflow rules. It is small, dynamic, and user-scoped.
- **Enterprise Documents** are **shared, static reference knowledge**. They belong in an external retrieval layer (Vector DB + Lexical Index + SQL Database + Object Storage), not inside agent memory.

### Format-Specific Ingestion Strategy
Treating all file types with a single naive text splitter breaks tables, charts, and numerical accuracy:

| File Type | Ingestion Strategy | Storage & Index |
| :--- | :--- | :--- |
| **PDF** (text, tables, images) | Layout-aware parsing (e.g., Docling / Unstructured) + Markdown/HTML table extraction + VLM captioning for charts/images | Hybrid Index (HNSW + BM25) + Object Store |
| **Word (`.docx`)** | Heading-tree chunking (`H1 > H2 > H3`) with parent headers prepended to each chunk | Hybrid Index (HNSW + BM25) |
| **PowerPoint (`.pptx`)** | One slide per chunk + speaker notes + VLM captioning for visual diagrams | Hybrid Index (HNSW + BM25) |
| **Excel (`.xlsx`)** | **Never chunk rows as plain text.** Load raw sheets into SQL/DuckDB; index only table schemas, column descriptions, and sample rows | PostgreSQL / DuckDB + Schema Index |

### Scaling to Millions of Chunks
1. **Incremental Ingestion:** Hash files (`SHA-256`) and track modification timestamps so only changed files are re-parsed.
2. **RBAC / ACL Pre-Filtering:** Tag every chunk with `department`, `doc_type`, and `acl_groups`. Enforce permissions at retrieval time—never rely on LLM prompts for security.
3. **Hybrid Search + RRF:** Combine **BM25** (exact SKUs, IDs, internal acronyms) with **Quantized HNSW** (semantic intent), merged via **Reciprocal Rank Fusion (RRF)**.
4. **Two-Stage Retrieval:** Retrieve top 50–100 candidates quickly, then refine to top 5–8 using a **Cross-Encoder Reranker**.

---

## 2. System Architecture Diagrams

### Offline Ingestion Pipeline (離線資料匯入管線)

```mermaid
flowchart LR
    A["200k+ Raw Files<br/>(PDF, Word, PPT, Excel)"] --> B["Smart Parsers<br/>(Layout, VLM & Schema)"]
    B --> C["Chunk & Embed<br/>(Parent-Child + ACL)"]
    B --> D[("SQL / Tabular DB<br/>(Excel & SQL Tables)")]
    C --> E[("Hybrid Index<br/>(HNSW + BM25 + ACL)")]
```

### Online Query & Agentic RAG Pipeline (線上查詢與生成管線)

```mermaid
flowchart LR
    Q["Employee Query<br/>(User ID + RBAC Role)"] --> R["Query Router<br/>(Semantic vs. SQL Path)"]
    R --> H["Hybrid Retrieval<br/>(BM25 + HNSW + ACL Filter)"]
    R --> S["SQL / Code Exec<br/>(Exact Math on Tables)"]
    H --> M["Rerank & Answer<br/>(Cross-Encoder + Citations)"]
    S --> M
```

---

## 3. Bilingual Whiteboard Explanation (English & 繁體中文)

### English
> "I'd split this into an **offline ingestion pipeline** and an **online query pipeline**, keeping the 200,000 files in a retrieval index rather than agent memory—agent memory is only for conversation state and user preferences.
>
> Offline, we don't treat all files the same. PDFs and Slides go through layout-aware parsing and VLM captioning for charts and tables; Word docs are chunked by heading hierarchy; and Excel sheets are loaded into a SQL database, with only their schemas indexed for search. Everything gets tagged with department and RBAC permissions, then stored in a Hybrid Index combining BM25 and quantized HNSW.
>
> Online, when an employee asks a question, a Query Router checks whether it needs unstructured document search or exact tabular computation. Unstructured queries run permission-filtered Hybrid Search plus a Cross-Encoder Reranker, while spreadsheet questions generate SQL or Python queries. Finally, the LLM synthesizes the answer with clickable source citations."

### 繁體中文 (Taiwan Mandarin)
> 「我會把整個系統拆成**離線資料匯入（Offline Ingestion）**和**線上查詢（Online Query）**兩條管線，並且把這 20 萬份文件放在外部檢索層，而不是塞進 Agent Memory——Agent Memory 只用來存對話紀錄和使用者偏好。
>
> 在離線端，我們會依照檔案格式分流處理：PDF 和簡報（PPT）會做版面解析（Layout Parsing），並用 VLM 為圖表和表格生成文字摘要；Word 依照標題階層切分（Chunking）；而 Excel 絕對不能直接切塊做向量搜尋，而是把原始資料存進關聯式資料庫（SQL/DuckDB），只把 Schema 和欄位說明放進向量索引。所有切塊都會加上部門與權限標籤（ACL），存進結合 **BM25 與量化 HNSW 的混合索引**。
>
> 在線上端，員工發問時先經過 **Query Router** 判斷意圖：非結構化問題走權限過濾後的混合檢索，再用 **Cross-Encoder Reranker** 精排；數據或統計問題則透過 Text-to-SQL 直接計算出精確數字。最後由 LLM 整合結果並附上來源引用連結。」

---

## 4. Implementation Roadmap (Next Steps)

- [ ] **Phase 1: Ingestion & Parsing** — Build format-specific parsers for PDF, DOCX, PPTX, and XLSX (DuckDB).
- [ ] **Phase 2: Hybrid Indexing & RBAC** — Set up Qdrant/Milvus (HNSW + BM25 + ACL metadata filtering).
- [ ] **Phase 3: Query Router & Text-to-SQL** — Route between unstructured RAG and structured SQL execution.
- [ ] **Phase 4: Reranking & Evaluation** — Add Cross-Encoder Reranker and RAGAS/benchmark evaluation suite.
