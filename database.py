# database.py
import sqlite3
import json
import asyncio
from typing import List, Dict, Any, Optional
import threading

class DatabaseManager:
    def __init__(self, db_path: str = "search_cache.db"):
        self.db_path = db_path
        self._lock = threading.Lock()
    
    async def initialize(self):
        """Initialize database with required tables"""
        def _init():
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS query_cache (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        query TEXT NOT NULL,
                        result TEXT NOT NULL,
                        timestamp REAL NOT NULL,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                conn.commit()
        
        await asyncio.get_event_loop().run_in_executor(None, _init)
    
    async def save_query_result(self, query: str, result: Dict[Any, Any]):
        """Save query result to database"""
        def _save():
            with self._lock:
                with sqlite3.connect(self.db_path) as conn:
                    conn.execute(
                        "INSERT INTO query_cache (query, result, timestamp) VALUES (?, ?, ?)",
                        (query, json.dumps(result), result.get('timestamp', 0))
                    )
                    conn.commit()
        
        await asyncio.get_event_loop().run_in_executor(None, _save)
    
    async def get_all_queries(self) -> List[Dict[str, Any]]:
        """Get all cached queries"""
        def _get():
            with self._lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.execute("SELECT query, result FROM query_cache")
                    results = []
                    for row in cursor.fetchall():
                        try:
                            results.append({
                                'query': row[0],
                                'result': json.loads(row[1])
                            })
                        except json.JSONDecodeError:
                            continue
                    return results
        
        return await asyncio.get_event_loop().run_in_executor(None, _get)