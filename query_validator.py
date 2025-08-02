# backend/query_validator.py (CORRECTED VERSION)
import os
import requests
from dotenv import load_dotenv
import re

load_dotenv()
HF_API_KEY = os.getenv("HF_API_KEY")

class QueryValidator:
    def __init__(self):
        if not HF_API_KEY:
            print("Warning: HF_API_KEY not found in .env file")
            
        self.hf_model = "facebook/bart-large-mnli"
        self.api_url = f"https://api-inference.huggingface.co/models/{self.hf_model}"
        self.headers = {"Authorization": f"Bearer {HF_API_KEY}"}
        
        # STEP 1: Basic invalid patterns (fundamental issues)
        self.basic_invalid_patterns = [
            r'^$',  # empty string
            r'^\s*$',  # only whitespace
            r'^[^a-zA-Z0-9\s]+$',  # no alphanumeric characters (only symbols)
            r'^.{1,2}$'  # too short (1-2 characters)
        ]
        
        # STEP 2: Personal task patterns (things AI can't physically do)
        self.personal_task_patterns = [
            # Physical actions with pets/animals
            r'\b(walk|take|feed|bathe|groom|pet|play with)\s+(my|the|a)\s+(pet|dog|cat|animal)\b',
            
            # Shopping/grocery tasks
            r'\b(add|put|include)\s+.+\s+to\s+(grocery|shopping|list)\b',
            r'\b(buy|purchase|get|shop for)\s+(groceries|food|items|things)\b',
            
            # Personal reminders/scheduling
            r'\b(remind|tell)\s+me\s+to\b',
            r'\bset\s+(a\s+)?(reminder|alarm|timer)\b',
            
            # Personal care/beauty
            r'\b(do|apply|put on)\s+(my|the)\s+(makeup|cosmetics|skincare)\b',
            r'\b(brush|comb|style)\s+(my|the)\s+hair\b',
            
            # Household tasks
            r'\b(clean|tidy|organize|vacuum|mop)\s+(my|the)\s+(room|house|apartment|kitchen|bathroom)\b',
            r'\b(wash|do)\s+(the\s+)?(dishes|laundry|clothes)\b',
            
            # Communication tasks
            r'\b(call|phone|text|message|email)\s+(mom|dad|friend|family|someone)\b',
            
            # Location-specific personal questions
            r'\bwhere\s+(do|did)\s+i\s+(live|go|put|leave)\b',
            r'\bwhere\s+(is|are)\s+my\b',
            
            # Physical movement commands
            r'\bgo\s+to\s+(the\s+)?(store|shop|market|gym|work)\b',
            r'\btake\s+me\s+to\b',
            
            # Cooking/food preparation
            r'\b(cook|make|prepare)\s+(dinner|lunch|breakfast|food)\b',
            
            # Personal schedule management
            r'\bcancel\s+(my\s+)?(appointment|meeting)\b',
            r'\bschedule\s+(a\s+)?(meeting|appointment)\b'
        ]
        
        # STEP 3: Information-seeking indicators (things that ARE valid for web search)
        self.valid_indicators = [
            # Question words
            r'\b(what|how|where|when|why|which|who)\b',
            
            # Seeking recommendations
            r'\b(best|top|good|recommend|suggest)\b',
            
            # Learning/information seeking
            r'\b(learn|study|understand|explain|guide|tutorial|help)\b',
            
            # Comparison/analysis
            r'\b(compare|difference|versus|vs|better)\b',
            
            # Current information
            r'\b(latest|recent|current|today|now|update)\b',
            
            # Research/facts
            r'\b(research|fact|information|data|statistics|report)\b',
            
            # Reviews/opinions
            r'\b(review|opinion|rating|feedback)\b',
            
            # Location-based information (not personal)
            r'\b(in|near|at)\s+[A-Z][a-z]+\b',  # "in Delhi", "near Mumbai"
            
            # How-to queries
            r'\bhow\s+to\b',
            
            # Definition/explanation seeking
            r'\b(define|meaning|definition|explain)\b'
        ]
    
    def validate_query(self, query: str) -> bool:
        """Validate if query is suitable for web search"""
        if not query:
            return False
            
        query = query.strip()
        query_lower = query.lower()
        
        # STEP 1: Check basic invalid patterns
        for pattern in self.basic_invalid_patterns:
            if re.search(pattern, query, re.IGNORECASE):
                return False
        
        # STEP 2: Check for personal task patterns (these make query INVALID)
        for pattern in self.personal_task_patterns:
            if re.search(pattern, query_lower, re.IGNORECASE):
                return False
        
        # STEP 3: Check for valid information-seeking patterns
        has_valid_indicators = False
        for pattern in self.valid_indicators:
            if re.search(pattern, query_lower, re.IGNORECASE):
                has_valid_indicators = True
                break
        
        # STEP 4: Use HuggingFace for ambiguous cases (only if no clear indicators)
        if not has_valid_indicators and HF_API_KEY:
            try:
                payload = {
                    "inputs": query,
                    "parameters": {
                        "candidate_labels": [
                            "information seeking question",
                            "personal task or command",
                            "nonsense or unclear"
                        ]
                    }
                }
                
                response = requests.post(self.api_url, headers=self.headers, json=payload, timeout=10)
                result = response.json()
                
                if "labels" in result and result["labels"]:
                    top_label = result["labels"][0]
                    confidence = result["scores"][0]
                    
                    print(f"[DEBUG] Query: '{query}'")
                    print(f"[DEBUG] AI Classification: {top_label} (confidence: {confidence:.3f})")
                    
                    # Valid if classified as information seeking with good confidence
                    return (top_label == "information seeking question" and confidence > 0.6)
            
            except Exception as e:
                print(f"HF API error: {e}")
        
        # STEP 5: Final decision
        # If we found valid indicators, it's valid
        # If no valid indicators and no personal task patterns, do a final check
        if has_valid_indicators:
            return True
        
        # Additional check for implicit questions (no question words but seeking info)
        implicit_valid_patterns = [
            r'\b[A-Z][a-z]+\s+(weather|temperature|climate)\b',  # "Delhi weather"
            r'\b(price|cost)\s+of\b',  # "price of iPhone"
            r'\b[A-Z][a-z]+\s+(restaurants|hotels|places)\b',  # "Delhi restaurants"
            r'\b(recipe|ingredients)\s+for\b',  # "recipe for pasta"
        ]
        
        for pattern in implicit_valid_patterns:
            if re.search(pattern, query, re.IGNORECASE):
                return True
        
        # If nothing matches, it's likely invalid
        return False

# Global instance
validator = QueryValidator()

def validate_query(query: str) -> bool:
    return validator.validate_query(query)

# Comprehensive test cases
if __name__ == "__main__":
    test_cases = [
        # VALID queries (should return True)
        ("Best places to visit in Delhi", True),
        ("How to fix a leaking tap", True),
        ("Weather in New York", True),
        ("What is the weather today", True),
        ("Best programming languages to learn in 2025", True),
        ("Can I go to Goa", True),  # Travel planning question
        ("Top restaurants in Mumbai", True),
        ("How to learn Python", True),
        ("Latest iPhone price", True),
        ("Delhi weather forecast", True),
        ("Compare iPhone vs Samsung", True),
        ("What is machine learning", True),
        
        # INVALID queries (should return False)
        ("Walk my pet tomorrow", False),
        ("Add apples to grocery", False),
        ("Buy groceries", False),
        ("Remind me to call mom", False),
        ("Do my makeup", False),
        ("Where do I live", False),
        ("Clean my room", False),
        ("Take me to the store", False),
        ("Cook dinner tonight", False),
        ("Call my friend", False),
        ("", False),  # Empty
        ("  ", False),  # Whitespace only
        ("!!!", False),  # Only symbols
        ("Go", False),  # Too short
        ("Feed my cat", False),
        ("Wash the dishes", False),
        ("Set a reminder", False),
        ("Schedule a meeting", False),
    ]
    
    print("=== QUERY VALIDATION TESTS ===\n")
    
    correct = 0
    total = len(test_cases)
    
    for query, expected in test_cases:
        result = validate_query(query)
        status = "✅ PASS" if result == expected else "❌ FAIL"
        validity = "VALID" if result else "INVALID"
        expected_validity = "VALID" if expected else "INVALID"
        
        print(f"{status} | {validity:7} | {query}")
        if result == expected:
            correct += 1
        else:
            print(f"       Expected: {expected_validity}")
        
    print(f"\n=== RESULTS: {correct}/{total} tests passed ({correct/total*100:.1f}%) ===")