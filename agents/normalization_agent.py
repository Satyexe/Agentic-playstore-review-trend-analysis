"""
Topic Normalization & Deduplication Agent: Critical component
Converts raw topics -> canonical topics using:
- Embedding similarity search
- Semantic reasoning
- Ontology memory
- Self-critique loop
"""

import os
import json
from typing import List, Dict, Optional, Tuple
from openai import OpenAI
from dotenv import load_dotenv
import numpy as np
from sentence_transformers import SentenceTransformer
import faiss
from datetime import datetime

load_dotenv()


class TopicNormalizationAgent:
    """
    Normalizes and deduplicates topics using semantic similarity and semantic reasoning.
    Maintains an ontology of canonical topics.
    """
    
    def __init__(self, ontology_file: str = "memory/topic_ontology.json", similarity_threshold: float = 0.75):
        self.ontology_file = ontology_file
        self.similarity_threshold = similarity_threshold
        api_key = os.getenv("OPENAI_API_KEY", "")
        self.client = OpenAI(api_key=api_key) if api_key else None
        
        # Load or initialize ontology
        self.ontology = self._load_ontology()
        
        # Initialize embedding model for semantic similarity
        try:
            self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
        except:
            # Fallback if sentence-transformers not available
            self.embedder = None
        
        # Build vector index for fast similarity search
        self._rebuild_index()
    
    def _load_ontology(self) -> Dict:
        """Load topic ontology from file or create new one."""
        os.makedirs(os.path.dirname(self.ontology_file), exist_ok=True)
        
        if os.path.exists(self.ontology_file):
            try:
                with open(self.ontology_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                pass
        
        return {
            "topics": [],
            "next_topic_id": 1
        }
    
    def _save_ontology(self):
        """Save ontology to file."""
        os.makedirs(os.path.dirname(self.ontology_file), exist_ok=True)
        with open(self.ontology_file, 'w', encoding='utf-8') as f:
            json.dump(self.ontology, f, indent=2, ensure_ascii=False)
    
    def _rebuild_index(self):
        """Rebuild FAISS index for fast similarity search."""
        topics = self.ontology.get("topics", [])
        
        if not topics or self.embedder is None:
            self.index = None
            self.index_to_topic_id = {}
            return
        
        # Extract canonical labels and aliases
        all_texts = []
        self.index_to_topic_id = {}
        
        for idx, topic in enumerate(topics):
            canonical = topic.get("canonical_label", "").lower()
            if canonical:
                all_texts.append(canonical)
                self.index_to_topic_id[len(all_texts) - 1] = topic["topic_id"]
            
            # Also add aliases to index
            for alias in topic.get("aliases", []):
                alias_lower = alias.lower()
                if alias_lower != canonical:
                    all_texts.append(alias_lower)
                    self.index_to_topic_id[len(all_texts) - 1] = topic["topic_id"]
        
        if not all_texts:
            self.index = None
            return
        
        # Generate embeddings
        embeddings = self.embedder.encode(all_texts, show_progress_bar=False)
        embeddings = embeddings.astype('float32')
        
        # Create FAISS index
        dimension = embeddings.shape[1]
        self.index = faiss.IndexFlatIP(dimension)  # Inner product for cosine similarity
        
        # Normalize embeddings for cosine similarity
        faiss.normalize_L2(embeddings)
        self.index.add(embeddings)
    
    def _compute_similarity(self, text1: str, text2: str) -> float:
        """Compute cosine similarity between two texts."""
        if self.embedder is None:
            # Simple word overlap fallback
            words1 = set(text1.lower().split())
            words2 = set(text2.lower().split())
            if not words1 or not words2:
                return 0.0
            intersection = words1.intersection(words2)
            union = words1.union(words2)
            return len(intersection) / len(union) if union else 0.0
        
        emb1 = self.embedder.encode([text1.lower()], show_progress_bar=False).astype('float32')
        emb2 = self.embedder.encode([text2.lower()], show_progress_bar=False).astype('float32')
        
        # Normalize for cosine similarity
        faiss.normalize_L2(emb1)
        faiss.normalize_L2(emb2)
        
        # Cosine similarity (dot product of normalized vectors)
        similarity = np.dot(emb1[0], emb2[0])
        return float(similarity)
    
    def _find_similar_topics(self, raw_topic: str, k: int = 5) -> List[Tuple[str, float]]:
        """
        Find similar topics in ontology using embedding similarity.
        
        Returns:
            List of (topic_id, similarity_score) tuples
        """
        if self.index is None or self.embedder is None:
            # Fallback to simple text matching
            results = []
            for topic in self.ontology.get("topics", []):
                canonical = topic.get("canonical_label", "").lower()
                similarity = self._compute_similarity(raw_topic, canonical)
                if similarity > 0.5:
                    results.append((topic["topic_id"], similarity))
            
            results.sort(key=lambda x: x[1], reverse=True)
            return results[:k]
        
        # Encode query
        query_emb = self.embedder.encode([raw_topic.lower()], show_progress_bar=False).astype('float32')
        faiss.normalize_L2(query_emb)
        
        # Search
        k = min(k, self.index.ntotal) if self.index.ntotal > 0 else 0
        if k == 0:
            return []
        
        similarities, indices = self.index.search(query_emb, k)
        
        results = []
        for sim, idx in zip(similarities[0], indices[0]):
            if idx in self.index_to_topic_id:
                topic_id = self.index_to_topic_id[idx]
                results.append((topic_id, float(sim)))
        
        return results
    
    def _llm_should_merge(self, raw_topic: str, canonical_topic: str) -> bool:
        """
        Use LLM to determine if raw topic should be merged with canonical topic.
        Self-critique loop: "Does this topic already exist?"
        """
        if self.client is None:
            # Fallback to similarity threshold if API not available
            similarity = self._compute_similarity(raw_topic, canonical_topic)
            return similarity >= self.similarity_threshold
        
        try:
            prompt = f"""You are analyzing customer feedback topics. Determine if these two topics refer to the SAME underlying issue or complaint.

Raw topic: "{raw_topic}"
Existing canonical topic: "{canonical_topic}"

Consider:
- Are they semantically the same?
- Do they describe the same problem/issue?
- Would a product team address them with the same solution?

Answer with ONLY "YES" or "NO"."""

            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are an expert at semantic topic analysis. Answer concisely with YES or NO."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=10
            )
            
            answer = response.choices[0].message.content.strip().upper()
            return answer.startswith("YES")
            
        except Exception as e:
            print(f"LLM merge check failed: {e}. Using similarity threshold.")
            # Fallback to similarity threshold
            similarity = self._compute_similarity(raw_topic, canonical_topic)
            return similarity >= self.similarity_threshold
    
    def _normalize_topic_with_llm(self, raw_topic: str, similar_topics: List[Tuple[str, float]]) -> Optional[str]:
        """
        Use LLM reasoning to determine the best canonical topic match.
        """
        if not similar_topics:
            return None
        
        # Get canonical labels for similar topics
        topic_map = {t["topic_id"]: t for t in self.ontology.get("topics", [])}
        similar_canonicals = [
            (topic_map[tid]["canonical_label"], sim)
            for tid, sim in similar_topics
            if tid in topic_map
        ]
        
        if not similar_canonicals:
            return None
        
        # Use LLM to decide if we should merge
        best_match = similar_canonicals[0]
        canonical_label, similarity = best_match
        
        if similarity >= self.similarity_threshold:
            # Check with LLM if they should be merged
            should_merge = self._llm_should_merge(raw_topic, canonical_label)
            if should_merge:
                return canonical_label
        
        return None
    
    def normalize_topic(self, raw_topic: str, created_date: str) -> str:
        """
        Normalize a raw topic to a canonical topic.
        Either merges with existing topic or creates new one.
        
        Args:
            raw_topic: Raw topic string from discovery agent
            created_date: Date when this topic was first seen
            
        Returns:
            Canonical topic label
        """
        # Find similar topics
        similar_topics = self._find_similar_topics(raw_topic, k=5)
        
        # Try to merge with existing topic using LLM reasoning
        if similar_topics:
            canonical_label = self._normalize_topic_with_llm(raw_topic, similar_topics)
            if canonical_label:
                # Merge: add alias to existing topic
                topic_id = similar_topics[0][0]
                topic_map = {t["topic_id"]: t for t in self.ontology.get("topics", [])}
                if topic_id in topic_map:
                    topic = topic_map[topic_id]
                    if "aliases" not in topic:
                        topic["aliases"] = []
                    if raw_topic not in topic["aliases"] and raw_topic != canonical_label:
                        topic["aliases"].append(raw_topic)
                    self._save_ontology()
                    return canonical_label
        
        # Create new canonical topic
        topic_id = f"topic_{self.ontology['next_topic_id']}"
        self.ontology['next_topic_id'] += 1
        
        new_topic = {
            "topic_id": topic_id,
            "canonical_label": raw_topic,
            "aliases": [],
            "category": self._infer_category(raw_topic),
            "created_date": created_date
        }
        
        self.ontology["topics"].append(new_topic)
        self._save_ontology()
        self._rebuild_index()  # Rebuild index with new topic
        
        return raw_topic
    
    def _infer_category(self, topic: str) -> str:
        """Infer category for a topic."""
        topic_lower = topic.lower()
        
        if any(word in topic_lower for word in ["delivery", "deliver", "partner", "driver"]):
            return "Delivery"
        elif any(word in topic_lower for word in ["food", "quality", "taste", "fresh", "cold", "hot"]):
            return "Food Quality"
        elif any(word in topic_lower for word in ["app", "crash", "slow", "freeze", "bug", "error"]):
            return "Technical"
        elif any(word in topic_lower for word in ["payment", "payment", "promo", "coupon", "discount"]):
            return "Payment/Pricing"
        elif any(word in topic_lower for word in ["support", "customer service", "help"]):
            return "Customer Support"
        elif any(word in topic_lower for word in ["order", "cancel", "wrong", "missing"]):
            return "Order Management"
        else:
            return "General"
    
    def process_reviews(self, reviews: List[Dict], date: str) -> List[Dict]:
        """
        Normalize topics for a batch of reviews.
        
        Args:
            reviews: List of reviews with 'raw_topics' field
            date: Date string for topic creation tracking
            
        Returns:
            List of reviews with 'canonical_topics' field added
        """
        processed = []
        
        for review in reviews:
            raw_topics = review.get('raw_topics', [])
            canonical_topics = []
            
            for raw_topic in raw_topics:
                canonical = self.normalize_topic(raw_topic, date)
                canonical_topics.append(canonical)
            
            processed_review = review.copy()
            processed_review['canonical_topics'] = list(set(canonical_topics))  # Remove duplicates
            processed.append(processed_review)
        
        return processed
    
    def get_all_canonical_topics(self) -> List[str]:
        """Get list of all canonical topic labels."""
        return [t["canonical_label"] for t in self.ontology.get("topics", [])]

