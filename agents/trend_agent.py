"""
Trend Aggregation Agent: Maintains daily counts and generates rolling 30-day window
"""

import pandas as pd
from typing import List, Dict
from datetime import datetime, timedelta
from collections import defaultdict
import os


class TrendAggregationAgent:
    """
    Aggregates topic frequencies by date and generates rolling 30-day trend reports.
    """
    
    def __init__(self):
        # Daily topic counts: {date: {canonical_topic: count}}
        self.daily_counts = defaultdict(lambda: defaultdict(int))
    
    def add_daily_reviews(self, date: str, reviews: List[Dict]):
        """
        Add reviews for a specific date and update counts.
        
        Args:
            date: Date string (YYYY-MM-DD)
            reviews: List of reviews with 'canonical_topics' field
        """
        topic_counts = defaultdict(int)
        
        for review in reviews:
            canonical_topics = review.get('canonical_topics', [])
            for topic in canonical_topics:
                topic_counts[topic] += 1
        
        # Update daily counts
        for topic, count in topic_counts.items():
            self.daily_counts[date][topic] = count
    
    def get_rolling_window(self, end_date: str, window_days: int = 30) -> pd.DataFrame:
        """
        Generate rolling window DataFrame.
        
        Args:
            end_date: End date (YYYY-MM-DD)
            window_days: Number of days in the window (default 30)
            
        Returns:
            DataFrame with topics as rows, dates as columns, counts as values
        """
        end = datetime.strptime(end_date, "%Y-%m-%d")
        start = end - timedelta(days=window_days - 1)
        
        # Generate date range
        date_range = []
        current = start
        while current <= end:
            date_range.append(current.strftime("%Y-%m-%d"))
            current += timedelta(days=1)
        
        # Collect all unique topics
        all_topics = set()
        for date in date_range:
            all_topics.update(self.daily_counts[date].keys())
        
        all_topics = sorted(list(all_topics))
        
        # Build DataFrame
        data = {}
        for topic in all_topics:
            data[topic] = [
                self.daily_counts[date].get(topic, 0)
                for date in date_range
            ]
        
        df = pd.DataFrame(data, index=date_range)
        df = df.T  # Transpose: topics as rows, dates as columns
        df.index.name = "Topic"
        
        return df
    
    def generate_report(self, end_date: str, output_file: str = None) -> pd.DataFrame:
        """
        Generate rolling 30-day trend report.
        
        Args:
            end_date: End date (YYYY-MM-DD)
            output_file: Optional path to save CSV
            
        Returns:
            DataFrame with trend data
        """
        df = self.get_rolling_window(end_date, window_days=30)
        
        # Save to CSV if output file specified
        if output_file:
            os.makedirs(os.path.dirname(output_file) if os.path.dirname(output_file) else ".", exist_ok=True)
            df.to_csv(output_file)
            print(f"Trend report saved to {output_file}")
        
        return df
    
    def reset(self):
        """Reset daily counts (for testing)."""
        self.daily_counts = defaultdict(lambda: defaultdict(int))
    
    def get_daily_counts(self):
        """Get the daily counts dictionary."""
        return dict(self.daily_counts)

