"""
Test script to verify Google Play Store scraping is working.
Run this to test the scraper with any app.
"""

import sys
from datetime import datetime, timedelta
from agents.ingestion_agent import IngestionAgent

def test_scraper(app_url: str = None):
    """Test the scraper with a real app."""
    
    if not app_url:
        # Default to Swiggy for testing
        app_url = "https://play.google.com/store/apps/details?id=in.swiggy.android"
    
    print("="*60)
    print("TESTING GOOGLE PLAY STORE SCRAPER")
    print("="*60)
    print(f"App URL: {app_url}")
    print()
    
    # Initialize agent
    agent = IngestionAgent(app_url)
    print(f"App ID extracted: {agent.app_id}")
    print(f"Scraper available: {agent.scraper_available}")
    print()
    
    if not agent.scraper_available:
        print("⚠️  google-play-scraper library not installed!")
        print("   Install it with: pip install google-play-scraper")
        print("   The system will use mock data instead.")
        return
    
    # Test fetching reviews for recent date (yesterday)
    test_date = datetime.now() - timedelta(days=1)
    print(f"Testing with date: {test_date.strftime('%Y-%m-%d')}")
    print()
    
    try:
        reviews = agent.fetch_reviews_for_date(test_date, max_reviews=10)
        
        print(f"✓ Successfully fetched {len(reviews)} reviews")
        print()
        
        if reviews:
            print("Sample reviews:")
            print("-" * 60)
            for i, review in enumerate(reviews[:3], 1):
                print(f"\nReview {i}:")
                print(f"  ID: {review.get('review_id', 'N/A')}")
                print(f"  Date: {review.get('date', 'N/A')}")
                print(f"  Rating: {review.get('rating', 'N/A')}/5")
                print(f"  Text: {review.get('text', 'N/A')[:100]}...")
            print()
        else:
            print("No reviews found for this date.")
            print("This is normal if the app has no reviews for that specific date.")
            print("Try testing with a more recent date or different app.")
            print()
            
            # Try with today's date
            today = datetime.now()
            print(f"Trying with today's date: {today.strftime('%Y-%m-%d')}")
            reviews_today = agent.fetch_reviews_for_date(today, max_reviews=10)
            print(f"Found {len(reviews_today)} reviews for today")
        
        print("="*60)
        print("✓ Scraper test completed successfully!")
        print("="*60)
        
    except Exception as e:
        print(f"✗ Error during testing: {e}")
        print()
        print("This might be due to:")
        print("  1. Network connectivity issues")
        print("  2. App not found on Google Play Store")
        print("  3. Rate limiting from Google Play Store")
        print()
        print("The system will use fallback methods (mock data) if scraper fails.")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    # Allow app URL as command line argument
    app_url = sys.argv[1] if len(sys.argv) > 1 else None
    test_scraper(app_url)

