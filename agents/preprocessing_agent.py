"""
Preprocessing Agent: Cleans text, removes spam, normalizes language
Preserves intent (does NOT over-lemmatize)
"""

import re
from typing import List, Dict
import unicodedata


class PreprocessingAgent:
    """
    Preprocesses review text while preserving semantic intent.
    Focuses on cleaning rather than aggressive normalization.
    """
    
    def __init__(self):
        # Common spam patterns
        self.spam_patterns = [
            r'^[A-Z\s]{20,}$',  # ALL CAPS
            r'[!]{3,}',  # Multiple exclamation marks
            r'(.)\1{10,}',  # Repeated characters (e.g., aaaaaaaaa)
            r'https?://\S+',  # URLs (though we'll keep some legitimate ones)
        ]
        
        # Minimum meaningful review length (after cleaning)
        self.min_length = 10
    
    def clean_text(self, text: str) -> str:
        """
        Clean text while preserving semantic meaning.
        
        Args:
            text: Raw review text
            
        Returns:
            Cleaned text
        """
        if not text or not isinstance(text, str):
            return ""
        
        # Normalize unicode characters
        text = unicodedata.normalize('NFKD', text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove leading/trailing whitespace
        text = text.strip()
        
        # Keep punctuation but normalize multiple spaces around it
        text = re.sub(r'\s+([,.!?;:])', r'\1', text)
        text = re.sub(r'([,.!?;:])\s+', r'\1 ', text)
        
        return text
    
    def is_spam(self, text: str) -> bool:
        """
        Detect spam reviews based on patterns.
        
        Args:
            text: Review text to check
            
        Returns:
            True if likely spam, False otherwise
        """
        if not text or len(text.strip()) < self.min_length:
            return True
        
        # Check spam patterns
        for pattern in self.spam_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        
        # Check for excessive repeated words (simple heuristic)
        words = text.lower().split()
        if len(words) > 5:
            word_counts = {}
            for word in words:
                word_counts[word] = word_counts.get(word, 0) + 1
            max_count = max(word_counts.values())
            if max_count > len(words) * 0.5:  # More than 50% same word
                return True
        
        return False
    
    def normalize_language(self, text: str) -> str:
        """
        Light normalization that preserves intent.
        We avoid aggressive lemmatization to keep semantic nuances.
        
        Args:
            text: Cleaned text
            
        Returns:
            Lightly normalized text
        """
        # Convert to lowercase for consistency
        text = text.lower()
        
        # Normalize common contractions (optional - can be removed if needed)
        contractions = {
            "don't": "do not",
            "won't": "will not",
            "can't": "cannot",
            "it's": "it is",
            "that's": "that is",
        }
        
        # Only normalize if it helps with understanding
        # In practice, we might keep contractions as they are
        # to preserve natural language patterns
        
        return text
    
    def process_review(self, review: Dict) -> Dict:
        """
        Process a single review.
        
        Args:
            review: Review dictionary with 'text' key
            
        Returns:
            Processed review with 'text' cleaned and 'is_spam' flag
        """
        original_text = review.get('text', '')
        cleaned_text = self.clean_text(original_text)
        
        # Normalize language
        normalized_text = self.normalize_language(cleaned_text)
        
        # Check for spam
        is_spam = self.is_spam(normalized_text)
        
        processed_review = review.copy()
        processed_review['text'] = normalized_text
        processed_review['is_spam'] = is_spam
        processed_review['original_text'] = original_text
        
        return processed_review
    
    def process_reviews(self, reviews: List[Dict]) -> List[Dict]:
        """
        Process a batch of reviews.
        
        Args:
            reviews: List of review dictionaries
            
        Returns:
            List of processed reviews (spam removed)
        """
        processed = []
        for review in reviews:
            processed_review = self.process_review(review)
            if not processed_review['is_spam']:
                processed.append(processed_review)
        
        return processed

