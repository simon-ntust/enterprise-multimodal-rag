from enum import Enum


class QueryRoute(str, Enum):
    UNSTRUCTURED_RAG = "unstructured_rag"
    TABULAR_SQL = "tabular_sql"


TABULAR_KEYWORDS = {
    "sum", "total", "average", "avg", "count", "how many",
    "budget", "salary", "salaries", "總計", "平均", "多少", "薪資",
}


def route_query(query: str) -> QueryRoute:
    q = query.lower()
    if any(kw in q for kw in TABULAR_KEYWORDS):
        return QueryRoute.TABULAR_SQL
    return QueryRoute.UNSTRUCTURED_RAG