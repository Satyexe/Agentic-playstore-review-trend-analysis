"""
Web Application for PulseGen Review Analysis System
Provides browser-based interface to view review analysis and trends
"""

from flask import Flask, render_template, jsonify, request, send_file
from io import BytesIO
import os
import json
import pandas as pd
from datetime import datetime, timedelta
from agents.ingestion_agent import IngestionAgent
from agents.preprocessing_agent import PreprocessingAgent
from agents.topic_discovery_agent import TopicDiscoveryAgent
from agents.normalization_agent import TopicNormalizationAgent
from agents.trend_agent import TrendAggregationAgent

app = Flask(__name__)

# Global variables
current_app_url = None
ingestion_agent = None
preprocessing_agent = None
topic_discovery_agent = None
normalization_agent = None
trend_agent = None

@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')

@app.route('/start_analysis', methods=['POST'])
def start_analysis():
    """Start analysis for an app"""
    global current_app_url, ingestion_agent, preprocessing_agent
    global topic_discovery_agent, normalization_agent, trend_agent
    
    data = request.json
    app_url = data.get('app_url', '')
    target_date_str = data.get('target_date', datetime.now().strftime('%Y-%m-%d'))
    
    if not app_url:
        return jsonify({'error': 'App URL is required'}), 400
    
    current_app_url = app_url
    
    # Initialize agents
    ingestion_agent = IngestionAgent(app_url, output_dir="data/raw_reviews")
    preprocessing_agent = PreprocessingAgent()
    topic_discovery_agent = TopicDiscoveryAgent()
    normalization_agent = TopicNormalizationAgent(ontology_file="memory/topic_ontology.json")
    trend_agent = TrendAggregationAgent()
    
    return jsonify({
        'status': 'started',
        'app_url': app_url,
        'target_date': target_date_str,
        'message': 'Analysis started'
    })

@app.route('/process_date', methods=['POST'])
def process_date():
    """Process reviews for a specific date"""
    global ingestion_agent, preprocessing_agent, topic_discovery_agent
    global normalization_agent, trend_agent
    
    data = request.json
    date_str = data.get('date')
    
    if not date_str or not ingestion_agent:
        return jsonify({'error': 'Date required and analysis must be started first'}), 400
    
    try:
        target_date = datetime.strptime(date_str, '%Y-%m-%d')
    except:
        return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
    
    # Step 1: Ingest reviews (fetch from Google Play Store)
    try:
        reviews = ingestion_agent.fetch_reviews_for_date(target_date, max_reviews=100)
    except Exception as e:
        return jsonify({
            'date': date_str,
            'reviews_count': 0,
            'status': 'error',
            'message': f'Error fetching reviews: {str(e)}'
        })
    
    if not reviews or len(reviews) == 0:
        return jsonify({
            'date': date_str,
            'reviews_count': 0,
            'status': 'no_reviews',
            'message': f'No reviews found for {date_str}. Trying recent dates...'
        })
    
    # Step 2: Preprocess
    processed_reviews = preprocessing_agent.process_reviews(reviews)
    
    if not processed_reviews:
        return jsonify({
            'date': date_str,
            'reviews_count': len(reviews),
            'processed_count': 0,
            'status': 'no_valid_reviews',
            'message': 'All reviews filtered as spam'
        })
    
    # Step 3: Discover topics
    reviews_with_topics = topic_discovery_agent.process_reviews(processed_reviews)
    
    # Step 4: Normalize topics
    reviews_normalized = normalization_agent.process_reviews(reviews_with_topics, date_str)
    
    # Step 5: Aggregate trends
    trend_agent.add_daily_reviews(date_str, reviews_normalized)
    
    # Count topics
    topic_counts = {}
    for review in reviews_normalized:
        for topic in review.get('canonical_topics', []):
            topic_counts[topic] = topic_counts.get(topic, 0) + 1
    
    return jsonify({
        'date': date_str,
        'reviews_count': len(reviews),
        'processed_count': len(processed_reviews),
        'topics_count': len(topic_counts),
        'topics': topic_counts,
        'sample_reviews': [r.get('text', '')[:100] for r in reviews[:3]],
        'status': 'success'
    })

@app.route('/get_trends', methods=['GET'])
def get_trends():
    """Get trend report - 30 days from target date going back"""
    global trend_agent
    
    target_date_str = request.args.get('target_date', datetime.now().strftime('%Y-%m-%d'))
    
    if not trend_agent:
        return jsonify({'error': 'No analysis data available. Please start analysis first.'}), 400
    
    try:
        # Get 30-day rolling window (T-30 to T)
        df = trend_agent.get_rolling_window(target_date_str, window_days=30)
        
        # Convert to JSON format
        trends_data = {
            'topics': df.index.tolist(),
            'dates': df.columns.tolist(),
            'data': df.to_dict('index')
        }
        
        return jsonify(trends_data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/download_trends_csv', methods=['GET'])
def download_trends_csv():
    """Download trend report as CSV file"""
    global trend_agent
    
    target_date_str = request.args.get('target_date', datetime.now().strftime('%Y-%m-%d'))
    
    if not trend_agent:
        return jsonify({'error': 'No analysis data available. Please start analysis first.'}), 400
    
    try:
        # Get 30-day rolling window (T-30 to T)
        df = trend_agent.get_rolling_window(target_date_str, window_days=30)
        
        # Create CSV in memory
        csv_buffer = BytesIO()
        df.to_csv(csv_buffer, encoding='utf-8')
        csv_buffer.seek(0)
        
        # Generate filename
        filename = f"trend_report_{target_date_str}.csv"
        
        # Return as downloadable file
        return send_file(
            csv_buffer,
            mimetype='text/csv',
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/get_reviews', methods=['GET'])
def get_reviews():
    """Get reviews organized by date and topic"""
    date_str = request.args.get('date')
    
    if not date_str:
        # Get all reviews organized by date
        reviews_by_date = {}
        reviews_dir = "data/raw_reviews"
        if os.path.exists(reviews_dir):
            for filename in sorted(os.listdir(reviews_dir)):
                if filename.startswith('reviews_') and filename.endswith('.json'):
                    try:
                        date_from_file = filename.replace('reviews_', '').replace('.json', '')
                        filepath = os.path.join(reviews_dir, filename)
                        with open(filepath, 'r', encoding='utf-8') as f:
                            reviews = json.load(f)
                            
                            # Try to get topics for these reviews
                            processed_reviews = []
                            if preprocessing_agent and topic_discovery_agent and normalization_agent:
                                try:
                                    processed = preprocessing_agent.process_reviews(reviews)
                                    with_topics = topic_discovery_agent.process_reviews(processed)
                                    normalized = normalization_agent.process_reviews(with_topics, date_from_file)
                                    
                                    for i, review in enumerate(reviews):
                                        if i < len(normalized):
                                            review['canonical_topics'] = normalized[i].get('canonical_topics', [])
                                        processed_reviews.append(review)
                                except:
                                    processed_reviews = reviews
                            else:
                                processed_reviews = reviews
                            
                            reviews_by_date[date_from_file] = processed_reviews
                    except Exception as e:
                        continue
        
        total_count = sum(len(r) for r in reviews_by_date.values())
        return jsonify({'reviews_by_date': reviews_by_date, 'count': total_count, 'total_reviews': total_count})
    
    cache_file = os.path.join("data/raw_reviews", f"reviews_{date_str}.json")
    
    if not os.path.exists(cache_file):
        return jsonify({'reviews': [], 'count': 0})
    
    try:
        with open(cache_file, 'r', encoding='utf-8') as f:
            reviews = json.load(f)
        
        # Try to get topics for these reviews
        processed_reviews = []
        if preprocessing_agent and topic_discovery_agent and normalization_agent:
            try:
                processed = preprocessing_agent.process_reviews(reviews)
                with_topics = topic_discovery_agent.process_reviews(processed)
                normalized = normalization_agent.process_reviews(with_topics, date_str)
                
                for i, review in enumerate(reviews):
                    if i < len(normalized):
                        review['canonical_topics'] = normalized[i].get('canonical_topics', [])
                    processed_reviews.append(review)
            except:
                processed_reviews = reviews
        else:
            processed_reviews = reviews
        
        return jsonify({'reviews': processed_reviews, 'count': len(processed_reviews)})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/get_topics', methods=['GET'])
def get_topics():
    """Get all topics from ontology"""
    ontology_file = "memory/topic_ontology.json"
    
    if not os.path.exists(ontology_file):
        return jsonify({'topics': []})
    
    try:
        with open(ontology_file, 'r', encoding='utf-8') as f:
            ontology = json.load(f)
        
        topics = ontology.get('topics', [])
        return jsonify({'topics': topics, 'count': len(topics)})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # Create necessary directories
    os.makedirs('data/raw_reviews', exist_ok=True)
    os.makedirs('memory', exist_ok=True)
    os.makedirs('output', exist_ok=True)
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)
    
    print("="*70)
    print("PulseGen Review Analysis System - Web Interface")
    print("="*70)
    print("\nStarting web server...")
    print("Open your browser and go to: http://127.0.0.1:5000")
    print("="*70)
    
    app.run(debug=True, host='127.0.0.1', port=5000)

