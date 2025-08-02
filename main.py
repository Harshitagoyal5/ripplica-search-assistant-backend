# backend/main.py
from fastapi import FastAPI
from pydantic import BaseModel
from typing import Dict, Any, Optional
from fastapi.middleware.cors import CORSMiddleware

# Relative import (backend package must have __init__.py)
from .query_validator import validate_query

app = FastAPI(title="Web Search Agent", version="1.0.0")

# CORS setup for Vite frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Models
class QueryRequest(BaseModel):
    query: str

class QueryResponse(BaseModel):
    query: str
    valid: bool
    result: Optional[Dict[Any, Any]] = None
    source: Optional[str] = None

# Root endpoint
@app.get("/api")
def home():
    return {"message": "Web Search Agent API is running"}

# Search endpoint
@app.post("/search", response_model=QueryResponse)
async def search_query(request: QueryRequest):
    query = request.query.strip()
    
    # Step 1: Validate query
    is_valid = validate_query(query)
    
    if not is_valid:
        return QueryResponse(
            query=query,
            valid=False,
            result={"message": "This is not a valid query."}
        )
    
    # Placeholder until similarity checker + scraping added
    return QueryResponse(
        query=query,
        valid=True,
        result={
            "message": f"Query '{query}' is valid. Web scraping will be implemented next.",
            "placeholder": True
        },
        source="placeholder"
    )

# Validation test endpoint
@app.get("/validate")
def validate_endpoint(q: str):
    is_valid = validate_query(q)
    return {"query": q, "valid": is_valid}

# Startup test validator
@app.on_event("startup")
async def test_validator():
    print("\n=== Testing Query Validator ===")
    test_queries = [
        "Best programming languages to learn in 2025",
        "How to fix a leaking tap",
        "Best places to visit in Delhi",
        "Walk my pet tomorrow",
        "Weather in New York",
        "Add apples to grocery",
        "Can I go to Goa",
        "Buy groceries",
        "Remind me to call mom",
        "What is the weather today",
        "Do my makeup",
        "Where do I live"
    ]
    
    for q in test_queries:
        result = validate_query(q)
        status = "✅ VALID" if result else "❌ INVALID"
        print(f"{status}: {q}")