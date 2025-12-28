"""
Topic Discovery Agent: Uses semantic processing to extract ALL possible topics with high recall
Over-generates topics per review to ensure high recall
"""

import os
import json
from typing import List, Dict
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()


class TopicDiscoveryAgent:
    """
    Extracts topics from reviews using semantic processing.
    Designed for high recall - extracts multiple topics per review.
    """
    
    def __init__(self, model: str = "gpt-4o-mini"):
        api_key = os.getenv("OPENAI_API_KEY", "")
        self.client = OpenAI(api_key=api_key) if api_key else None
        self.model = model
        
        # System prompt for high-recall topic extraction
        self.system_prompt = """You are an expert at analyzing customer feedback and extracting specific, actionable topics.

Your goal is to identify ALL distinct topics, issues, complaints, feature requests, and feedback mentioned in a review.

Rules:
1. Extract MULTIPLE topics if the review mentions multiple things
2. Be SPECIFIC - "Delivery partner rude" not just "Bad service"
3. Focus on ACTIONABLE topics that product teams can address
4. Include:
   - Specific issues/problems
   - Feature requests
   - Complaints about specific features
   - Praise for specific features
   - Service quality issues
   - Technical problems
5. Use clear, concise labels (3-5 words max per topic)
6. Extract topics as they appear in the review - don't combine unrelated topics

Output format: JSON array of topic strings.
Example: ["Delivery late", "Food cold", "Delivery partner rude"]"""

    def extract_topics(self, review_text: str) -> List[str]:
        """
        Extract topics from a single review using LLM.
        
        Args:
            review_text: Preprocessed review text
            
        Returns:
            List of extracted topic strings
        """
        if not review_text or len(review_text.strip()) < 10:
            return []
        
        # Use fallback if API not available
        if self.client is None:
            return self._fallback_extract_topics(review_text)
        
        try:
            user_prompt = f"""Analyze this customer review and extract ALL distinct topics, issues, complaints, or feedback mentioned:

Review: "{review_text}"

Return a JSON array of topic strings. Extract multiple topics if multiple things are mentioned. Be specific and actionable."""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.3,  # Lower temperature for more consistent extraction
                response_format={"type": "json_object"} if "gpt-4" in self.model else None
            )
            
            content = response.choices[0].message.content.strip()
            
            # Parse JSON response
            # Handle both {"topics": [...]} and [...] formats
            try:
                parsed = json.loads(content)
                if isinstance(parsed, dict):
                    topics = parsed.get("topics", [])
                elif isinstance(parsed, list):
                    topics = parsed
                else:
                    topics = []
            except json.JSONDecodeError:
                # Fallback: try to extract topics from text response
                topics = self._extract_topics_from_text(content)
            
            # Ensure we return a list of strings
            topics = [str(t).strip() for t in topics if t and str(t).strip()]
            
            return topics
            
        except Exception as e:
            # Fallback to rule-based extraction if API fails
            print(f"Error in LLM extraction: {e}. Using fallback method.")
            return self._fallback_extract_topics(review_text)
    
    def _extract_topics_from_text(self, text: str) -> List[str]:
        """Fallback method to extract topics from text response."""
        # Try to find JSON array in the text
        import re
        matches = re.findall(r'\[(.*?)\]', text)
        if matches:
            try:
                topics = json.loads('[' + matches[0] + ']')
                return [str(t).strip('"\'') for t in topics]
            except:
                pass
        
        # Otherwise split by common delimiters
        topics = [t.strip(' -•\n"\'') for t in text.split('\n') if t.strip()]
        return [t for t in topics if len(t) > 3]
    
    def _fallback_extract_topics(self, review_text: str) -> List[str]:
        """
        Rule-based fallback topic extraction.
        Used when LLM API is unavailable.
        """
        topics = []
        text_lower = review_text.lower()
        
        # Common topic patterns
        topic_keywords = {
            "delivery late": ["late", "delayed", "delay", "slow delivery"],
            "delivery partner rude": ["rude", "impolite", "bad behavior", "unprofessional"],
            "food cold": ["cold", "not hot", "temperature"],
            "food quality": ["quality", "taste", "fresh", "stale"],
            "order cancelled": ["cancelled", "canceled", "cancellation"],
            "wrong order": ["wrong", "incorrect", "missing items"],
            "app crash": ["crash", "crashed", "not working", "freeze"],
            "payment issue": ["payment", "payment failed", "payment gateway"],
            "promo code": ["promo", "coupon", "discount", "offer"],
            "customer support": ["support", "customer service", "help"],
        }
        
        for topic, keywords in topic_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                topics.append(topic)
        
        return topics if topics else ["General feedback"]
    
    def process_review(self, review: Dict) -> Dict:
        """
        Extract topics from a review.
        
        Args:
            review: Review dictionary with 'text' key
            
        Returns:
            Review with 'raw_topics' list added
        """
        review_text = review.get('text', '')
        raw_topics = self.extract_topics(review_text)
        
        processed_review = review.copy()
        processed_review['raw_topics'] = raw_topics
        
        return processed_review
    
    def process_reviews(self, reviews: List[Dict]) -> List[Dict]:
        """
        Process a batch of reviews and extract topics.
        
        Args:
            reviews: List of processed reviews
            
        Returns:
            List of reviews with raw_topics added
        """
        processed = []
        for review in reviews:
            processed_review = self.process_review(review)
            processed.append(processed_review)
        
        return processed

