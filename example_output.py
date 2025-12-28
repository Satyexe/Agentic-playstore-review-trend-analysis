"""
Example script to demonstrate the complete workflow:
1. Scrape Zomato reviews
2. Extract topics (like "late delivery", "food quality", etc.)
3. Store them date-wise
4. Generate trend report

This shows exactly what the system does step by step.
"""

import sys
from datetime import datetime, timedelta
from agents.ingestion_agent import IngestionAgent
from agents.preprocessing_agent import PreprocessingAgent
from agents.topic_discovery_agent import TopicDiscoveryAgent
from agents.normalization_agent import TopicNormalizationAgent
from agents.trend_agent import TrendAggregationAgent
import pandas as pd

def demonstrate_workflow(app_url: str = None, num_days: int = 5):
    """
    Demonstrate the complete workflow with example output.
    """
    if not app_url:
        # Use Zomato as example
        app_url = "https://play.google.com/store/apps/details?id=com.zomato.ordering"
    
    print("="*70)
    print("PULSEGEN REVIEW ANALYSIS SYSTEM - COMPLETE WORKFLOW DEMONSTRATION")
    print("="*70)
    print(f"\nApp: {app_url}")
    print(f"Analyzing last {num_days} days")
    print("\nThis demonstrates:")
    print("1. ✅ Scraping reviews from Google Play Store")
    print("2. ✅ Extracting topics (e.g., 'late delivery', 'food quality')")
    print("3. ✅ Storing reviews date-wise and day-wise")
    print("4. ✅ Generating trend report with topic frequencies")
    print("\n" + "="*70 + "\n")
    
    # Initialize all agents
    print("Initializing agents...")
    ingestion_agent = IngestionAgent(app_url)
    preprocessing_agent = PreprocessingAgent()
    topic_discovery_agent = TopicDiscoveryAgent()
    normalization_agent = TopicNormalizationAgent()
    trend_agent = TrendAggregationAgent()
    print("✓ All agents initialized\n")
    
    # Process last N days
    end_date = datetime.now()
    start_date = end_date - timedelta(days=num_days - 1)
    
    print(f"Processing reviews from {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}\n")
    
    current_date = start_date
    day_count = 0
    
    while current_date <= end_date and day_count < num_days:
        day_count += 1
        date_str = current_date.strftime("%Y-%m-%d")
        
        print(f"\n{'─'*70}")
        print(f"DAY {day_count}: {date_str}")
        print(f"{'─'*70}")
        
        # Step 1: Ingest reviews
        print(f"\n[Step 1] Scraping reviews from Google Play Store...")
        reviews = ingestion_agent.fetch_reviews_for_date(current_date, max_reviews=20)
        print(f"  → Found {len(reviews)} reviews for {date_str}")
        
        if reviews:
            print(f"  → Sample review: \"{reviews[0].get('text', '')[:80]}...\"")
        
        if not reviews:
            print(f"  → No reviews found, moving to next day...")
            current_date += timedelta(days=1)
            continue
        
        # Step 2: Preprocess
        print(f"\n[Step 2] Preprocessing reviews...")
        processed_reviews = preprocessing_agent.process_reviews(reviews)
        print(f"  → {len(processed_reviews)} reviews after spam removal")
        
        # Step 3: Extract topics
        print(f"\n[Step 3] Extracting topics using AI...")
        reviews_with_topics = topic_discovery_agent.process_reviews(processed_reviews[:3])  # Limit for demo
        
        # Show extracted topics
        all_raw_topics = []
        for review in reviews_with_topics:
            raw_topics = review.get('raw_topics', [])
            all_raw_topics.extend(raw_topics)
            if raw_topics:
                print(f"  → Review topics: {', '.join(raw_topics[:3])}")
        
        # Process all reviews
        reviews_with_topics = topic_discovery_agent.process_reviews(processed_reviews)
        
        # Step 4: Normalize topics (merge similar ones like "late delivery", "delivery late", etc.)
        print(f"\n[Step 4] Normalizing and merging similar topics...")
        reviews_normalized = normalization_agent.process_reviews(reviews_with_topics, date_str)
        
        # Count topics
        topic_counts = {}
        for review in reviews_normalized:
            for topic in review.get('canonical_topics', []):
                topic_counts[topic] = topic_counts.get(topic, 0) + 1
        
        print(f"  → Canonical topics found: {len(topic_counts)}")
        if topic_counts:
            top_topics = sorted(topic_counts.items(), key=lambda x: x[1], reverse=True)[:5]
            print(f"  → Top topics: {', '.join([f'{t}({c})' for t, c in top_topics])}")
        
        # Step 5: Aggregate trends
        print(f"\n[Step 5] Storing trends date-wise...")
        trend_agent.add_daily_reviews(date_str, reviews_normalized)
        print(f"  → Added to daily trend aggregation")
        
        current_date += timedelta(days=1)
        
        # Limit to avoid too long demo
        if day_count >= num_days:
            break
    
    # Generate final report
    print(f"\n\n{'='*70}")
    print("GENERATING FINAL TREND REPORT")
    print(f"{'='*70}\n")
    
    end_date_str = end_date.strftime("%Y-%m-%d")
    df = trend_agent.generate_report(end_date_str, output_file=f"output/trend_report_{end_date_str}.csv")
    
    print(f"\n📊 TREND REPORT SUMMARY")
    print(f"{'─'*70}")
    print(f"Total Topics Found: {len(df)}")
    print(f"Date Range: {df.columns[0]} to {df.columns[-1]}")
    print(f"Total Mentions: {df.sum().sum()}")
    
    if len(df) > 0:
        print(f"\n📈 TOP 10 TOPICS BY FREQUENCY:")
        print(f"{'─'*70}")
        topic_totals = df.sum(axis=1).sort_values(ascending=False).head(10)
        
        for idx, (topic, total) in enumerate(topic_totals.items(), 1):
            print(f"{idx:2d}. {topic:40s} → {int(total):4d} mentions")
        
        print(f"\n📅 TOPIC FREQUENCY BY DATE (Sample - Top 5 topics):")
        print(f"{'─'*70}")
        top_5_topics = topic_totals.head(5).index.tolist()
        sample_df = df.loc[top_5_topics]
        
        # Show in table format
        print(f"\n{'Topic':<40} ", end="")
        for col in sample_df.columns[:min(5, len(sample_df.columns))]:
            print(f"{col[-5:]:>6}", end="")  # Show last 5 chars of date
        print()
        print(f"{'─'*70}")
        
        for topic in top_5_topics:
            print(f"{topic:<40} ", end="")
            for col in sample_df.columns[:min(5, len(sample_df.columns))]:
                count = int(sample_df.loc[topic, col])
                print(f"{count:>6}", end="")
            print()
    
    print(f"\n{'='*70}")
    print(f"✅ Complete! Report saved to: output/trend_report_{end_date_str}.csv")
    print(f"{'='*70}\n")
    
    print("📝 WHAT THIS SHOWS:")
    print("  • Reviews scraped from Google Play Store ✓")
    print("  • Topics extracted (like 'late delivery', 'food quality') ✓")
    print("  • Stored date-wise and day-wise ✓")
    print("  • Trend report with frequencies by date ✓")
    print("\nThis is exactly what the system does for the full date range!")
    
    return df


if __name__ == "__main__":
    # Allow customization via command line
    app_url = sys.argv[1] if len(sys.argv) > 1 else None
    num_days = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    
    demonstrate_workflow(app_url, num_days)

