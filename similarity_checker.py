# similarity_checker.py
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from typing import Optional, Dict, Any
from .database import DatabaseManager

class SimilarityChecker:
    def __init__(self, similarity_threshold: float = 0.75):
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        self.similarity_threshold = similarity_threshold
        self.db_manager = DatabaseManager()
    
    async def find_similar_query(self, query: str) -> Optional[Dict[Any, Any]]:
        """Find similar query in database and return cached results"""
        try:
            # Get all cached queries
            cached_queries = await self.db_manager.get_all_queries()
            
            if not cached_queries:
                return None
            
            # Encode the input query
            query_embedding = self.model.encode([query])
            
            # Get embeddings for all cached queries
            cached_texts = [item['query'] for item in cached_queries]
            cached_embeddings = self.model.encode(cached_texts)
            
            # Calculate similarities
            similarities = cosine_similarity(query_embedding, cached_embeddings)[0]
            
            # Find the most similar query
            max_similarity_idx = np.argmax(similarities)
            max_similarity = similarities[max_similarity_idx]
            
            if max_similarity >= self.similarity_threshold:
                similar_query = cached_queries[max_similarity_idx]
                print(f"Found similar query: '{similar_query['query']}' (similarity: {max_similarity:.3f})")
                return {
                    'query': similar_query['query'],
                    'result': similar_query['result'],
                    'similarity': max_similarity
                }
            
            return None
            
        except Exception as e:
            print(f"Similarity check error: {e}")
            return None