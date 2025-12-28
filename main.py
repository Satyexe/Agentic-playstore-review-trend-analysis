"""
Main Orchestrator: Daily batch processing loop
Processes reviews from June 1, 2024 to target date T
"""

import os
import sys
from datetime import datetime, timedelta
from dotenv import load_dotenv

from agents.ingestion_agent import IngestionAgent
from agents.preprocessing_agent import PreprocessingAgent
from agents.topic_discovery_agent import TopicDiscoveryAgent
from agents.normalization_agent import TopicNormalizationAgent
from agents.trend_agent import TrendAggregationAgent

load_dotenv()


def process_daily_batch(
    date: datetime,
    ingestion_agent: IngestionAgent,
    preprocessing_agent: PreprocessingAgent,
    topic_discovery_agent: TopicDiscoveryAgent,
    normalization_agent: TopicNormalizationAgent,
    trend_agent: TrendAggregationAgent
):
    """
    Process a single day's batch of reviews.
    
    Args:
        date: Date to process
        ingestion_agent: Ingestion agent instance
        preprocessing_agent: Preprocessing agent instance
        topic_discovery_agent: Topic discovery agent instance
        normalization_agent: Normalization agent instance
        trend_agent: Trend aggregation agent instance
    """
    date_str = date.strftime("%Y-%m-%d")
    print(f"\n{'='*60}")
    print(f"Processing batch for {date_str}")
    print(f"{'='*60}")
    
    # Step 1: Ingest reviews
    print(f"[1/5] Ingesting reviews for {date_str}...")
    reviews = ingestion_agent.fetch_reviews_for_date(date)
    print(f"  -> Fetched {len(reviews)} reviews")
    
    if not reviews:
        print(f"  -> No reviews found for {date_str}, skipping...")
        return
    
    # Step 2: Preprocess reviews
    print(f"[2/5] Preprocessing reviews...")
    processed_reviews = preprocessing_agent.process_reviews(reviews)
    print(f"  -> {len(processed_reviews)} reviews after spam removal (removed {len(reviews) - len(processed_reviews)} spam)")
    
    if not processed_reviews:
        print(f"  -> No valid reviews after preprocessing, skipping...")
        return
    
    # Step 3: Discover topics (high recall extraction)
    print(f"[3/5] Discovering topics using LLM...")
    reviews_with_topics = topic_discovery_agent.process_reviews(processed_reviews)
    
    # Count total raw topics extracted
    total_raw_topics = sum(len(r.get('raw_topics', [])) for r in reviews_with_topics)
    print(f"  -> Extracted {total_raw_topics} raw topics (high recall)")
    
    # Step 4: Normalize and deduplicate topics
    print(f"[4/5] Normalizing and deduplicating topics...")
    reviews_normalized = normalization_agent.process_reviews(reviews_with_topics, date_str)
    
    # Count canonical topics
    all_canonical = set()
    for r in reviews_normalized:
        all_canonical.update(r.get('canonical_topics', []))
    print(f"  -> Normalized to {len(all_canonical)} canonical topics")
    
    # Step 5: Aggregate trends
    print(f"[5/5] Aggregating daily trends...")
    trend_agent.add_daily_reviews(date_str, reviews_normalized)
    print(f"  -> Updated daily counts")
    
    print(f"✓ Batch processing complete for {date_str}\n")


def main():
    """Main execution function."""
    
    # Configuration
    DEFAULT_APP_URL = "https://play.google.com/store/apps/details?id=in.swiggy.android"
    DEFAULT_START_DATE = "2024-06-01"
    
    # Parse arguments
    if len(sys.argv) < 2:
        print("Usage: python main.py <target_date> [app_url]")
        print(f"Example: python main.py 2024-06-30 \"{DEFAULT_APP_URL}\"")
        print(f"\nUsing defaults:")
        print(f"  Target date: {datetime.now().strftime('%Y-%m-%d')}")
        print(f"  App URL: {DEFAULT_APP_URL}")
        print(f"  Start date: {DEFAULT_START_DATE}")
        
        target_date_str = datetime.now().strftime("%Y-%m-%d")
        app_url = DEFAULT_APP_URL
    else:
        target_date_str = sys.argv[1]
        app_url = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_APP_URL
    
    # Parse dates
    try:
        start_date = datetime.strptime(DEFAULT_START_DATE, "%Y-%m-%d")
        target_date = datetime.strptime(target_date_str, "%Y-%m-%d")
    except ValueError as e:
        print(f"Error: Invalid date format. Use YYYY-MM-DD")
        print(f"Error details: {e}")
        sys.exit(1)
    
    if target_date < start_date:
        print(f"Error: Target date ({target_date_str}) must be after start date ({DEFAULT_START_DATE})")
        sys.exit(1)
    
    print("="*70)
    print("REVIEW ANALYSIS SYSTEM")
    print("="*70)
    print(f"App URL: {app_url}")
    print(f"Start Date: {start_date.strftime('%Y-%m-%d')}")
    print(f"Target Date: {target_date.strftime('%Y-%m-%d')}")
    print(f"Total days to process: {(target_date - start_date).days + 1}")
    print("\nWhat this system does:")
    print("  - Scrapes reviews from Google Play Store")
    print("  - Extracts topics (like 'late delivery', 'food quality', etc.)")
    print("  - Stores reviews date-wise and day-wise")
    print("  - Generates trend report with topic frequencies by date")
    print("="*70)
    
    # Initialize agents
    print("\nInitializing agents...")
    ingestion_agent = IngestionAgent(app_url, output_dir="data/raw_reviews")
    preprocessing_agent = PreprocessingAgent()
    topic_discovery_agent = TopicDiscoveryAgent()
    normalization_agent = TopicNormalizationAgent(ontology_file="memory/topic_ontology.json")
    trend_agent = TrendAggregationAgent()
    print("[OK] All agents initialized\n")
    
    # Daily batch processing loop
    current_date = start_date
    total_days = (target_date - start_date).days + 1
    processed_days = 0
    
    while current_date <= target_date:
        try:
            process_daily_batch(
                current_date,
                ingestion_agent,
                preprocessing_agent,
                topic_discovery_agent,
                normalization_agent,
                trend_agent
            )
            processed_days += 1
            current_date += timedelta(days=1)
        except KeyboardInterrupt:
            print("\n\nProcessing interrupted by user.")
            break
        except Exception as e:
            print(f"\nError processing {current_date.strftime('%Y-%m-%d')}: {e}")
            print("Continuing with next date...")
            current_date += timedelta(days=1)
            continue
    
    # Generate final report
    print("\n" + "="*60)
    print("GENERATING FINAL TREND REPORT")
    print("="*60)
    
    output_file = f"output/trend_report_{target_date_str}.csv"
    df = trend_agent.generate_report(target_date_str, output_file=output_file)
    
    print(f"\nReport Summary:")
    print(f"  -> Total topics: {len(df)}")
    print(f"  -> Date range: {df.columns[0]} to {df.columns[-1]}")
    print(f"  -> Total mentions: {df.sum().sum()}")
    print(f"\nTop 10 topics by total frequency:")
    top_topics = df.sum(axis=1).sort_values(ascending=False).head(10)
    for topic, count in top_topics.items():
        print(f"  {topic}: {count}")
    
    print(f"\n[OK] Report saved to {output_file}")
    print("="*60)
    
    return df


if __name__ == "__main__":
    df = main()

