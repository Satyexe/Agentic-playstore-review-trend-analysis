"""
Ingestion Agent: Fetches Google Play Store reviews by date
Uses google-play-scraper library for real scraping
"""

import json
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import time

# Import google-play-scraper with fallback
try:
    from google_play_scraper import app, Sort, reviews_all, reviews
    from google_play_scraper.exceptions import NotFoundError
    SCRAPER_AVAILABLE = True
except ImportError:
    SCRAPER_AVAILABLE = False
    print("Warning: google-play-scraper not available. Install with: pip install google-play-scraper")
    import random


class IngestionAgent:
    """
    Fetches Google Play Store reviews for a specific app and date range.
    Uses google-play-scraper library for real scraping from Google Play Store.
    """
    
    def __init__(self, app_url: str, output_dir: str = "data/raw_reviews"):
        self.app_url = app_url
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        self.scraper_available = SCRAPER_AVAILABLE
        
        # Extract app ID from URL
        if "id=" in app_url:
            self.app_id = app_url.split("id=")[1].split("&")[0].strip()
        elif "/store/apps/details?id=" in app_url:
            self.app_id = app_url.split("/store/apps/details?id=")[1].split("&")[0].split("/")[0].strip()
        else:
            # If URL format is different, try to extract from end of URL
            # Default to Swiggy if URL format is different
            self.app_id = "in.swiggy.android"
            print(f"Warning: Could not extract app ID from URL. Using default: {self.app_id}")
        
        print(f"Initialized IngestionAgent for app: {self.app_id}")
    
    def fetch_reviews_for_date(self, target_date: datetime, max_reviews: int = 1000) -> List[Dict]:
        """
        Fetch reviews for a specific date from Google Play Store.
        
        Args:
            target_date: The date to fetch reviews for
            max_reviews: Maximum number of reviews to fetch
            
        Returns:
            List of review dictionaries with review_id, date, rating, text
        """
        date_str = target_date.strftime("%Y-%m-%d")
        
        # Check if we already have cached reviews for this date
        cache_file = os.path.join(self.output_dir, f"reviews_{date_str}.json")
        if os.path.exists(cache_file):
            with open(cache_file, 'r', encoding='utf-8') as f:
                cached_reviews = json.load(f)
                print(f"  -> Loaded {len(cached_reviews)} cached reviews for {date_str}")
                return cached_reviews
        
        if not self.scraper_available:
            print(f"  -> Scraper not available, using mock data for {date_str}")
            reviews_data = self._generate_mock_reviews(target_date, min(max_reviews, 100))
        else:
            # Fetch real reviews from Google Play Store
            reviews_data = self._fetch_real_reviews(target_date, max_reviews)
        
        # Save to cache
        if reviews_data:
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(reviews_data, f, indent=2, ensure_ascii=False)
        
        return reviews_data
    
    def _fetch_real_reviews(self, target_date: datetime, max_reviews: int) -> List[Dict]:
        """
        Fetch real reviews from Google Play Store using google-play-scraper.
        Filters reviews to match the target date.
        """
        try:
            target_date_str = target_date.strftime("%Y-%m-%d")
            filtered_reviews = []
            
            # Fetch reviews in batches until we have enough or run out
            # Google Play Store API limits to 500 reviews per request
            batch_size = 500
            total_fetched = 0
            continuation_token = None
            max_iterations = 5  # Limit iterations to avoid infinite loops
            
            for iteration in range(max_iterations):
                try:
                    # Fetch a batch of reviews
                    if continuation_token:
                        result, continuation_token = reviews(
                            self.app_id,
                            lang='en',
                            country='us',
                            sort=Sort.NEWEST,
                            count=batch_size,
                            continuation_token=continuation_token
                        )
                    else:
                        result, continuation_token = reviews(
                            self.app_id,
                            lang='en',
                            country='us',
                            sort=Sort.NEWEST,
                            count=batch_size
                        )
                    
                    # Filter reviews by target date
                    for review in result:
                        review_date = self._parse_review_date(review.get('at'))
                        if review_date and review_date.date() == target_date.date():
                            formatted_review = {
                                "review_id": review.get('reviewId', f"rev_{target_date_str}_{len(filtered_reviews)}"),
                                "date": target_date_str,
                                "rating": review.get('score', 0),
                                "text": review.get('content', '').strip()
                            }
                            if formatted_review['text']:  # Only add if text exists
                                filtered_reviews.append(formatted_review)
                                total_fetched += 1
                        
                        # Stop if we have enough reviews
                        if len(filtered_reviews) >= max_reviews:
                            break
                    
                    # If we have enough reviews or no continuation token, stop
                    if len(filtered_reviews) >= max_reviews or not continuation_token:
                        break
                    
                    # If the reviews are getting too old, stop searching
                    if result and len(result) > 0:
                        oldest_review_date = self._parse_review_date(result[-1].get('at'))
                        if oldest_review_date and oldest_review_date.date() < target_date.date():
                            # We've gone past the target date, stop
                            break
                    
                    # Small delay to avoid rate limiting
                    time.sleep(0.5)
                    
                except Exception as e:
                    print(f"  -> Warning: Error fetching batch {iteration + 1}: {e}")
                    break
            
            print(f"  -> Fetched {len(filtered_reviews)} reviews for {target_date_str} from Google Play Store")
            
            # If we found very few reviews, that's okay - it might be an old date with few reviews
            if len(filtered_reviews) == 0:
                print(f"  -> No reviews found for {target_date_str}. This date may have no reviews or app may not exist.")
            
            return filtered_reviews
            
        except NotFoundError:
            print(f"  -> Error: App '{self.app_id}' not found on Google Play Store")
            print(f"  -> Please check the app ID is correct")
            print(f"  -> Falling back to mock data")
            return self._generate_mock_reviews(target_date, min(max_reviews, 100))
        except Exception as e:
            print(f"  -> Error fetching reviews: {str(e)}")
            print(f"  -> Falling back to mock data")
            return self._generate_mock_reviews(target_date, min(max_reviews, 100))
    
    def _parse_review_date(self, date_value) -> Optional[datetime]:
        """
        Parse review date from various formats returned by the scraper.
        """
        if not date_value:
            return None
        
        try:
            # Handle datetime object directly
            if isinstance(date_value, datetime):
                return date_value
            
            # Handle string formats
            if isinstance(date_value, str):
                # Try ISO format
                try:
                    return datetime.fromisoformat(date_value.replace('Z', '+00:00'))
                except:
                    pass
                
                # Try parsing common date formats
                for fmt in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d']:
                    try:
                        return datetime.strptime(date_value, fmt)
                    except:
                        continue
            
            # Handle timestamp (seconds since epoch)
            if isinstance(date_value, (int, float)):
                return datetime.fromtimestamp(date_value)
            
        except Exception:
            pass
        
        return None
    
    def _generate_mock_reviews(self, target_date: datetime, count: int) -> List[Dict]:
        """
        Generate realistic mock reviews for demonstration.
        In production, replace this with actual API integration.
        """
        # Sample review templates based on common food delivery app issues
        review_templates = [
            ("Delivery was late by 30 minutes. Food was cold when it arrived.", 2),
            ("Delivery partner was very rude and unprofessional.", 1),
            ("Order got cancelled without any notification. Very disappointed.", 1),
            ("Food quality was excellent! Quick delivery too.", 5),
            ("App crashed multiple times while placing order.", 2),
            ("Payment gateway not working properly. Failed multiple times.", 2),
            ("Great app! Easy to use and fast delivery.", 5),
            ("Restaurant forgot to include items from my order.", 3),
            ("Delivery partner called to confirm address. Very courteous.", 4),
            ("Food packaging was damaged. Food spilled out.", 2),
            ("Promo codes not applying correctly.", 3),
            ("Loved the new UI update! Much more user-friendly.", 5),
            ("Delivery partner couldn't find my address. Had to guide via call.", 3),
            ("Order arrived on time and food was hot. Perfect!", 5),
            ("App is too slow. Takes forever to load restaurants.", 2),
            ("Customer support was not helpful at all.", 2),
            ("Great variety of restaurants. Love the options!", 4),
            ("Wrong order delivered. Very frustrating experience.", 1),
            ("Delivery charges are too high.", 3),
            ("Food was stale and not fresh. Quality issue.", 2),
            ("Easy refund process. Good customer service.", 4),
            ("GPS tracking not working properly.", 3),
            ("Multiple order cancellations without reason.", 1),
            ("Interface is confusing. Hard to navigate.", 2),
            ("Excellent food quality and timely delivery!", 5),
        ]
        
        reviews = []
        for i in range(count):
            template_text, base_rating = random.choice(review_templates)
            
            # Add some variation to make reviews more realistic
            variations = [
                "",
                " Highly recommend!",
                " Will use again.",
                " Not satisfied.",
                " Very disappointed.",
                " Need improvement.",
            ]
            review_text = template_text + random.choice(variations)
            
            review = {
                "review_id": f"rev_{target_date.strftime('%Y%m%d')}_{i+1:06d}",
                "date": target_date.strftime("%Y-%m-%d"),
                "rating": base_rating,
                "text": review_text
            }
            reviews.append(review)
        
        return reviews
    
    def fetch_reviews_date_range(self, start_date: datetime, end_date: datetime) -> Dict[str, List[Dict]]:
        """
        Fetch reviews for a date range.
        
        Args:
            start_date: Start date (inclusive)
            end_date: End date (inclusive)
            
        Returns:
            Dictionary mapping dates to lists of reviews
        """
        all_reviews = {}
        current_date = start_date
        
        while current_date <= end_date:
            date_str = current_date.strftime("%Y-%m-%d")
            reviews = self.fetch_reviews_for_date(current_date)
            all_reviews[date_str] = reviews
            current_date += timedelta(days=1)
        
        return all_reviews

