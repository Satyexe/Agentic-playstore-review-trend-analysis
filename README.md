# PulseGen Review Analysis System

## Problem Statement

Analyze Google Play Store reviews for a popular app (default: Swiggy) and generate a rolling 30-day trend analysis report. The system must extract issues, complaints, feature requests, and feedback with high recall, prevent topic fragmentation, and dynamically merge/evolve topics.

## Why Semantic Processing (Not LDA/Classical Topic Modeling)

Traditional topic modeling approaches (LDA, TopicBERT, clustering) have fundamental limitations:

1. **Fixed Vocabulary**: Cannot adapt to new terminology or evolving language patterns
2. **No Semantic Understanding**: Cannot understand that "Delivery guy was rude" and "Delivery partner behaved badly" refer to the same issue
3. **Static Topics**: Cannot merge or evolve topics dynamically as new data arrives
4. **Low Recall**: Tend to miss nuanced topics or merge distinct issues incorrectly
5. **No Reasoning**: Cannot apply domain knowledge or context-aware merging decisions

**Semantic Processing Approach Benefits:**
- ✅ Advanced semantic reasoning for topic understanding
- ✅ Dynamic topic ontology that evolves over time
- ✅ Embedding-based similarity for deduplication
- ✅ Self-critique loops ("Does this topic already exist?")
- ✅ High recall extraction (over-generate, then normalize)
- ✅ Production-ready with real-time adaptation

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    DAILY BATCH PROCESSING LOOP                  │
│              (June 1, 2024 → Target Date T)                    │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  1. INGESTION AGENT                                             │
│     • Fetches Google Play Store reviews by date                 │
│     • Output: {review_id, date, rating, text}                   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  2. PREPROCESSING AGENT                                         │
│     • Cleans text (normalize unicode, whitespace)               │
│     • Removes spam (pattern detection)                          │
│     • Normalizes language (preserves intent)                    │
│     • Output: Cleaned review text                               │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  3. TOPIC DISCOVERY AGENT (High Recall)                         │
│     • Uses semantic processing to extract ALL possible topics   │
│     • Over-generates (multiple topics per review)               │
│     • Output: List of raw topic strings                         │
│     • Example: ["Delivery late", "Food cold", "Rude delivery"]  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  4. TOPIC NORMALIZATION & DEDUPLICATION AGENT (CRITICAL)        │
│     ┌─────────────────────────────────────────────────────────┐ │
│     │ a. Embedding Similarity Search                          │ │
│     │    • FAISS vector search on topic embeddings            │ │
│     │    • Finds semantically similar existing topics         │ │
│     ├─────────────────────────────────────────────────────────┤ │
│     │ b. Semantic Reasoning                                   │ │
│     │    • "Should these topics be merged?"                   │ │
│     │    • Self-critique: "Does this topic already exist?"    │ │
│     ├─────────────────────────────────────────────────────────┤ │
│     │ c. Ontology Memory                                      │ │
│     │    • Stores canonical topics with aliases               │ │
│     │    • Structure: {topic_id, canonical_label, aliases}    │ │
│     └─────────────────────────────────────────────────────────┘ │
│     Output: Canonical topic labels                              │
│     Example: "Delivery partner rude" (merged from 3 variants)   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  5. TREND AGGREGATION AGENT                                     │
│     • Maintains daily topic counts                              │
│     • Generates rolling 30-day window                           │
│     • Output: CSV + Pandas DataFrame                            │
│     • Format: Rows = Topics, Columns = Dates, Cells = Counts   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    TOPIC ONTOLOGY MEMORY                         │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │ {                                                          │ │
│  │   "topic_id": "topic_1",                                  │ │
│  │   "canonical_label": "Delivery partner rude",             │ │
│  │   "aliases": ["Delivery guy was rude",                    │ │
│  │               "Delivery partner behaved badly"],           │ │
│  │   "category": "Delivery",                                  │ │
│  │   "created_date": "2024-06-01"                            │ │
│  │ }                                                          │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

## Topic Deduplication Strategy

### Three-Layer Approach

1. **Embedding Similarity (Fast Filter)**
   - Use sentence transformers to encode topics
   - FAISS index for fast similarity search (cosine similarity)
   - Threshold: 0.75 similarity score
   - Returns top-k candidates for semantic evaluation

2. **Semantic Reasoning (Precise Decision)**
   - For candidate matches, evaluate: "Are these the same topic?"
   - Considers semantic equivalence and product team perspective
   - Example decision:
     - "Delivery guy was rude" + "Delivery partner behaved badly" → **MERGE** ✓
     - "Food cold" + "App crash" → **SEPARATE** ✓

3. **Ontology Memory (Persistent Storage)**
   - Merged topics maintain aliases list
   - Future raw topics check against both canonical labels and aliases
   - Enables topic evolution over time

### Topic Evolution Logic

- **New Topic**: If no similar topic exists → Create new canonical topic
- **Merge**: If similar topic exists and semantic reasoning confirms merge → Add as alias to existing
- **Split**: If topic becomes too broad → Manual split (future enhancement)
- **Rename**: Canonical label can be updated if better name emerges

## Project Structure

```
pulsegen-ai-agent/
├── agents/
│   ├── __init__.py
│   ├── ingestion_agent.py          # Fetches Google Play reviews
│   ├── preprocessing_agent.py       # Text cleaning, spam removal
│   ├── topic_discovery_agent.py     # Semantic high-recall extraction
│   ├── normalization_agent.py       # Deduplication & ontology management
│   └── trend_agent.py               # Daily aggregation & 30-day rolling window
│
├── memory/
│   └── topic_ontology.json          # Persistent topic ontology storage
│
├── data/
│   └── raw_reviews/                 # Cached review data by date
│       └── reviews_YYYY-MM-DD.json
│
├── output/
│   └── trend_report_YYYY-MM-DD.csv  # Generated trend reports
│
├── main.py                          # Main orchestrator (batch loop)
├── requirements.txt                 # Python dependencies
├── .env.example                     # Environment variables template
├── .gitignore                       # Git ignore rules
└── README.md                        # This file
```

## Installation

### Prerequisites

- Python 3.8+
- Optional API key for enhanced topic extraction (system works with fallback methods)

### Setup

1. **Clone or navigate to the project directory:**
   ```bash
   cd pulsegen-ai-agent
   ```

2. **Create virtual environment (recommended):**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   ```bash
   # Copy the example file
   cp env.example .env  # On Windows: copy env.example .env
   # Edit .env and add your API key (OPENAI_API_KEY)
   ```

   Or set environment variable directly:
   ```bash
   export OPENAI_API_KEY="your-api-key-here"  # On Windows: $env:OPENAI_API_KEY="your-api-key-here"
   ```

5. **Verify setup (optional):**
   ```bash
   python test_setup.py
   ```

## Usage

### Basic Usage

```bash
python main.py <target_date> [app_url]
```

**Examples:**
```bash
# Analyze Swiggy reviews from June 1, 2024 to June 30, 2024
python main.py 2024-06-30

# Analyze a different app
python main.py 2024-06-30 "https://play.google.com/store/apps/details?id=com.zomato.ordering"
```

### Output

The system generates:
1. **Topic Ontology** (`memory/topic_ontology.json`): Persistent storage of all canonical topics
2. **Trend Report** (`output/trend_report_YYYY-MM-DD.csv`): Rolling 30-day trend analysis

**Trend Report Format:**
```csv
Topic,2024-06-01,2024-06-02,2024-06-03,...,2024-06-30
Delivery issue,12,8,15,...,23
Delivery partner rude,8,12,6,...,9
Food quality,5,7,4,...,11
App crash,3,2,5,...,1
...
```

### Processing Flow

1. **Daily Batch Loop**: Processes reviews day-by-day from June 1, 2024 to target date
2. **Incremental Processing**: Each day's reviews are processed independently
3. **Ontology Evolution**: Topics are merged/created dynamically as new reviews arrive
4. **Trend Aggregation**: Daily counts are maintained and rolled into 30-day windows

## Configuration

### Default Settings

- **Start Date**: June 1, 2024 (hardcoded, can be modified in `main.py`)
- **Rolling Window**: 30 days
- **Similarity Threshold**: 0.75 (in `normalization_agent.py`)
- **Model**: Configurable model settings (can be changed in agent constructors)

### Customization

- **Similarity Threshold**: Edit `TopicNormalizationAgent.__init__()` in `normalization_agent.py`
- **Model Settings**: Edit `TopicDiscoveryAgent.__init__()` and `TopicNormalizationAgent._llm_should_merge()`
- **Start Date**: Modify `DEFAULT_START_DATE` in `main.py`

## API Integration Notes

### Google Play Store Reviews

The system now uses **real scraping** via the `google-play-scraper` library! 

**✅ Real Scraping Implemented:**
- Uses `google-play-scraper` library for actual Google Play Store data
- Automatically extracts app ID from any Google Play Store URL
- Fetches real reviews and filters by date
- Handles rate limiting and errors gracefully
- Falls back to mock data if scraping fails

**Install the scraper:**
```bash
pip install google-play-scraper
```

**Usage:**
```bash
# Test scraper
python test_scraper.py "https://play.google.com/store/apps/details?id=in.swiggy.android"

# Run full analysis with real scraping
python main.py 2024-06-30 "https://play.google.com/store/apps/details?id=in.swiggy.android"
```

See `SCRAPER_INFO.md` for detailed information about the scraper implementation.

**Alternative Options** (if scraper doesn't work):
1. **Google Play Console API** (requires service account)
2. **Third-Party APIs**: AppTweak, AppAnnie, 42matters

## Technical Details

### Agent Communication

- Agents process data sequentially in pipeline fashion
- Each agent receives output from previous agent
- No direct inter-agent communication (simplified architecture)

### Memory Management

- **Topic Ontology**: JSON file (can be migrated to database for scale)
- **Daily Counts**: In-memory during processing, aggregated into DataFrame
- **Review Cache**: JSON files per date for re-processing capability

### Performance Considerations

- **API Calls**: Rate limits apply, consider batching if needed
- **FAISS Index**: Rebuilt after each new topic (can be optimized)
- **Embedding Cache**: Consider caching embeddings for repeated queries

### Error Handling

- API failures fall back to rule-based methods
- Individual date failures don't stop entire batch
- Progress is logged for debugging

## Future Enhancements

1. **Topic Splitting**: Detect when canonical topics become too broad
2. **Topic Hierarchies**: Parent-child relationships (e.g., "Delivery" → "Late" / "Rude")
3. **Sentiment Analysis**: Track positive vs negative mentions per topic
4. **Database Backend**: Replace JSON files with SQL/NoSQL for scale
5. **Real-time Processing**: Process reviews as they arrive (not just daily batches)
6. **Multi-app Support**: Compare trends across multiple apps
7. **Advanced Visualization**: Interactive dashboards for trend analysis



