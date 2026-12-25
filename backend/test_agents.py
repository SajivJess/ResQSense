
import requests
import json
import time

def test_analyze():
    url = "http://localhost:8000/analyze"
    payload = {
        "text": "flood everywhere road blocked ppl stuked",
        "sender_id": "tester",
        "timestamp": None,
        "location": None
    }
    
    print(f"Sending request to {url}...")
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
        
        print("\n" + "="*50)
        print("RESPONSE RECEIVED")
        print("="*50)
        
        multi_agent = data.get('multi_agent', {})
        print(f"Need: {multi_agent.get('need')}")
        print(f"Location: {multi_agent.get('location')}")
        print(f"Urgency: {multi_agent.get('urgency')}")
        print(f"Escalation Reason: {multi_agent.get('escalation_reason')}")
        
        # Check Decision Reasoning
        raw_decision = multi_agent.get('raw_decision', {})
        print(f"Confidence: {multi_agent.get('confidence')}")
        print(f"Reasoning: {raw_decision.get('reasoning')}")
        print(f"Escalation Level: {multi_agent.get('escalation_level')}")
        
        # Check Raw News
        print("\n[NEWS GROUNDING]")
        raw_news = multi_agent.get('raw_news')
        if raw_news:
            print(f"Active Emergency: {raw_news.get('is_active_emergency_zone')}")
            print(f"Urgency Boost: {raw_news.get('urgency_boost')}")
            print(f"Recommendation: {raw_news.get('recommendation')}")
        else:
            print("No news data found.")
            
        # Check Raw POI
        print("\n[POI ANALYSIS]")
        raw_poi = multi_agent.get('raw_poi')
        if raw_poi:
            print(f"Query: '{raw_poi.get('query_landmark')}' in '{raw_poi.get('query_area')}'")
            print(f"Predictions Found: {len(raw_poi.get('predictions', []))}")
            if raw_poi.get('predictions'):
                top = raw_poi['predictions'][0]
                print(f"Top Prediction: {top.get('poi_name')} ({top.get('confidence')})")
                print(f"Reason: {top.get('reason')}")
        else:
            print("No POI data found.")
            
        print("\n[AGENT TRACES]")
        for trace in multi_agent.get('agent_traces', []):
            status = "ERROR" if trace.get('error') else "OK"
            print(f"[{status}] {trace.get('agent_name')}: {trace.get('output_summary')}")
            if trace.get('error'):
                print(f"   Error: {trace.get('error')}")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_analyze()
