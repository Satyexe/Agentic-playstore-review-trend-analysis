"""
Quick setup verification script.
Tests if all dependencies are installed and basic functionality works.
"""

import sys
import os

def test_imports():
    """Test if all required packages can be imported."""
    print("Testing imports...")
    
    try:
        import pandas
        print("  ✓ pandas")
    except ImportError as e:
        print(f"  ✗ pandas: {e}")
        return False
    
    try:
        import numpy
        print("  ✓ numpy")
    except ImportError as e:
        print(f"  ✗ numpy: {e}")
        return False
    
    try:
        import openai
        print("  ✓ openai")
    except ImportError as e:
        print(f"  ✗ openai: {e}")
        return False
    
    try:
        import faiss
        print("  ✓ faiss-cpu")
    except ImportError as e:
        print(f"  ✗ faiss-cpu: {e}")
        return False
    
    try:
        from sentence_transformers import SentenceTransformer
        print("  ✓ sentence-transformers")
    except ImportError as e:
        print(f"  ✗ sentence-transformers: {e}")
        return False
    
    try:
        from dotenv import load_dotenv
        print("  ✓ python-dotenv")
    except ImportError as e:
        print(f"  ✗ python-dotenv: {e}")
        return False
    
    return True

def test_agents():
    """Test if agents can be instantiated."""
    print("\nTesting agent instantiation...")
    
    try:
        from agents.ingestion_agent import IngestionAgent
        agent = IngestionAgent("https://play.google.com/store/apps/details?id=in.swiggy.android")
        print("  ✓ IngestionAgent")
    except Exception as e:
        print(f"  ✗ IngestionAgent: {e}")
        return False
    
    try:
        from agents.preprocessing_agent import PreprocessingAgent
        agent = PreprocessingAgent()
        print("  ✓ PreprocessingAgent")
    except Exception as e:
        print(f"  ✗ PreprocessingAgent: {e}")
        return False
    
    try:
        from agents.topic_discovery_agent import TopicDiscoveryAgent
        agent = TopicDiscoveryAgent()
        print("  ✓ TopicDiscoveryAgent")
    except Exception as e:
        print(f"  ✗ TopicDiscoveryAgent: {e}")
        return False
    
    try:
        from agents.normalization_agent import TopicNormalizationAgent
        agent = TopicNormalizationAgent()
        print("  ✓ TopicNormalizationAgent")
    except Exception as e:
        print(f"  ✗ TopicNormalizationAgent: {e}")
        return False
    
    try:
        from agents.trend_agent import TrendAggregationAgent
        agent = TrendAggregationAgent()
        print("  ✓ TrendAggregationAgent")
    except Exception as e:
        print(f"  ✗ TrendAggregationAgent: {e}")
        return False
    
    return True

def test_env():
    """Test environment configuration."""
    print("\nTesting environment...")
    
    from dotenv import load_dotenv
    load_dotenv()
    
    api_key = os.getenv("OPENAI_API_KEY", "")
    if api_key and api_key != "your_openai_api_key_here":
        print("  ✓ LLM API key is set")
        return True
    else:
        print("  ⚠ LLM API key not set (will use fallback methods)")
        print("    Set OPENAI_API_KEY in .env file or environment variable for full functionality")
        return True  # Not critical, fallback methods exist

def main():
    """Run all tests."""
    print("="*60)
    print("PulseGen Review Analysis System - Setup Verification")
    print("="*60)
    
    all_passed = True
    
    all_passed = test_imports() and all_passed
    all_passed = test_agents() and all_passed
    test_env()  # Not critical
    
    print("\n" + "="*60)
    if all_passed:
        print("✓ All critical tests passed!")
        print("\nYou can now run: python main.py 2024-06-30")
    else:
        print("✗ Some tests failed. Please install missing dependencies:")
        print("  pip install -r requirements.txt")
    print("="*60)
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())

