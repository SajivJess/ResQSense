# GRASP - Intelligent Emergency Response NER Pipeline

A comprehensive Python system for disaster/emergency response message intelligence, featuring **situation-level reasoning** beyond basic NLP.

## 🚀 Core Innovation: Intelligence Layer

Beyond entity extraction, GRASP provides **temporal reasoning**, **silence detection**, and **cognitive load management** for real-world emergency response control rooms.

## Features

### 🧹 Basic Normalization (`text_normalizer.py`)
- **Lowercase conversion** - Uniform text casing
- **URL removal** - Remove HTTP/HTTPS links and emails
- **Emoji removal** - Clean emoji characters
- **Special character removal** - Remove or keep punctuation
- **Repeated character normalization** - "heellppp" → "hellpp"
- **Whitespace trimming** - Remove extra spaces and tabs
- **Unicode normalization** - Convert to ASCII representation

### 🚀 Advanced Normalization (`advanced_normalizer.py`)
- **spaCy integration** - Linguistic processing and NER
- **NLTK support** - Stopword removal, stemming, lemmatization
- **clean-text library** - Additional cleaning capabilities
- **Named Entity Recognition** - Extract entities from text
- **Multiple normalization strategies** - Basic, spaCy, cleantext, hybrid

### 🎯 Rule-Based Information Extraction (`rule_based_extractor.py`)
- **Need Detection** - Food, water, medical, shelter, rescue, transport, etc.
- **Quantity Extraction** - Numbers + units (e.g., "10 bottles", "5 families")
- **Location Extraction** - Places, proximity patterns, distance-based locations
- **Urgency Classification** - Critical, high, normal, low urgency levels
- **Fast & Explainable** - Dictionary and regex-based extraction
- **Emergency Response** - Optimized for disaster/crisis scenarios

### 🤖 LLM-Assisted Refinement (`llm_refiner.py`)
- **Intelligent Reasoning** - Google Gemini API integration
- **Quantity Inference** - "family" → ~4 people, "couple" → 2 people
- **Location Interpretation** - "near old bridge" → specific area with context
- **Urgency Reasoning** - Detailed explanations for urgency levels (1-5 scale)
- **JSON Output** - Structured, parseable results with confidence scores

### 🛡️ Fallback Logic Handler (`fallback_handler.py`)
- **Uncertain Need** - Inferred from context keywords (e.g., "stuck" → rescue)
- **Uncertain Quantity** - Applied default estimates (e.g., "family" → ~4 people)
- **Uncertain Location** - Fuzzy matched to landmarks (e.g., "near river" → River area)
- **Uncertain Urgency** - Scored using keyword intensity (0-10 scale)
- **Confidence Tracking** - Every decision includes confidence percentage
- **Transparent Reasoning** - Human-readable explanations for all fallbacks

### 🎯 Complete Pipeline (`complete_pipeline.py`)
- **8-Stage Processing** - Normalization → Rule-Based → LLM → Fallback → Volatility → Area Monitor → Load Manager → Final Output
- **Transparent Results** - All fields include confidence scores and reasoning
- **Batch Processing** - Process multiple messages efficiently
- **JSON Export** - Machine-readable output format
- **Explainable AI** - Every extraction decision is explained

---

## 🧠 Intelligence Layer (Breakthrough Innovations)

### ⚡ Innovation 1: Urgency Volatility Detection (`urgency_volatility.py`)
**Time-Based Escalation Engine**
- **Temporal Reasoning** - Urgency increases over time for unresolved situations
- **Repeat Detection** - Same sender/area repeated distress triggers escalation
- **Severity Tracking** - Increasing keywords boost urgency automatically
- **No External Data** - Uses only your existing message data
- **Explainable** - Every escalation includes reasoning and confidence

**Example Output:**
```json
{
  "base_urgency": 55,
  "volatility_boost": 20,
  "final_urgency": 75,
  "escalation_level": "high",
  "reason": "Repeated unresolved distress from same area within 30 minutes",
  "contributing_factors": [
    "Repeated distress from same area (3 times)",
    "Unresolved for 35 minutes",
    "No resources assigned yet"
  ]
}
```

### 🔍 Innovation 2: Silent Area Monitor (`silent_area_monitor.py`)
**Negative Signal Awareness - Detecting Dangerous Silence**
- **Silence ≠ Safety** - Flags high-risk areas with suspiciously low activity
- **Expected vs Actual** - Compares message density against baseline
- **Communication Gaps** - Could indicate infrastructure failure
- **Ground Verification** - Recommends patrol/verification actions
- **Prevents Bias** - Stops "loud areas only" resource allocation

**Example Output:**
```json
{
  "area": "Pallavaram",
  "hazard_context": "Severe flood warning",
  "expected_reports": 4.8,
  "actual_reports": 0,
  "silence_score": 87,
  "status": "Silent Risk Zone",
  "recommended_action": "Immediate ground verification / Check communication infrastructure"
}
```

### 🎯 Innovation 3: Dispatcher Load Manager (`dispatcher_load_manager.py`)
**Decision Friction Scoring - Protecting Human Performance**
- **Cognitive Load Control** - Prevents decision paralysis from alert overload
- **Smart Clustering** - Groups similar alerts by location/need/time
- **Priority Capping** - Limits concurrent critical alerts
- **Real-Time Monitoring** - Tracks dispatcher cognitive load (0-100 scale)
- **Human-Centered** - Optimizes human decision performance, not just AI

**Example Output:**
```json
{
  "alert_group": "Tambaram Flood Cluster",
  "alerts_merged": 6,
  "displayed_as": 1,
  "cognitive_load_score": 67.3,
  "reason": "Clustered similar alerts to prevent dispatcher overload",
  "recommended_action": "HIGH LOAD: Prioritize critical incidents only"
}
```

---

## Installation

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Download spaCy Model

```bash
python -m spacy download en_core_web_sm
```

### 3. Download NLTK Data (automatic on first run)

The system will automatically download required NLTK data on first use.

## Usage

### Quick Start: Complete Intelligence Pipeline

```python
from complete_pipeline import CompleteNERPipeline
from datetime import datetime

# Initialize pipeline (optional LLM support)
pipeline = CompleteNERPipeline(use_llm=False)

# Set hazard contexts for area monitoring
pipeline.area_monitor.set_hazard_context("Tambaram", "Flash flood warning")

# Process single message
result = pipeline.process(
    text="Need water urgently in Tambaram School area",
    sender_id="person_001",
    timestamp=datetime.now()
)

print(f"Final Urgency: {result['volatility']['final_urgency']}")
print(f"Escalation: {result['volatility']['reason']}")

# Process batch with intelligence
messages = [
    "Need help in Tambaram",
    "Still stuck in Tambaram, water rising",
    "Medical emergency in Saidapet"
]

batch_results = pipeline.process_batch(messages)

# Get situation summary
summary = pipeline.get_situation_summary()
print(f"Critical Alerts: {summary['dispatcher_summary']['critical_alerts']}")
print(f"Silent Zones: {len(summary['critical_silent_zones'])}")
```

### Individual Intelligence Modules

#### 1. Urgency Volatility Engine

```python
from urgency_volatility import UrgencyVolatilityEngine
from datetime import datetime, timedelta

engine = UrgencyVolatilityEngine()
base_time = datetime.now()

# Message 1: Initial report
result1 = engine.analyze_volatility(
    message_text="Need water in Tambaram",
    base_urgency=45.0,
    location="Tambaram",
    sender_id="person_001",
    timestamp=base_time
)

# Message 2: Same person, 30 minutes later (will escalate!)
result2 = engine.analyze_volatility(
    message_text="Still need water, situation worse",
    base_urgency=50.0,
    location="Tambaram",
    sender_id="person_001",
    timestamp=base_time + timedelta(minutes=30)
)

print(f"Urgency: {result1.base_urgency} → {result2.final_urgency}")
print(f"Boost: +{result2.volatility_boost}")
print(f"Reason: {result2.reason}")
```

#### 2. Silent Area Monitor

```python
from silent_area_monitor import SilentAreaMonitor

monitor = SilentAreaMonitor()

# Set hazard context
monitor.set_hazard_context("Pallavaram", "Severe flood warning")

# Record messages (or lack thereof)
monitor.record_message("Tambaram", message_text="Help needed")
monitor.record_message("Saidapet", message_text="Water shortage")
# Pallavaram: no messages (suspicious!)

# Analyze all areas
results = monitor.analyze_all_areas()

for result in results:
    if result.status == "Silent Risk Zone":
        print(f"⚠️ {result.area}: {result.recommended_action}")
```

#### 3. Dispatcher Load Manager

```python
from dispatcher_load_manager import DispatcherLoadManager

manager = DispatcherLoadManager(max_concurrent_critical=3)

# Add alerts
manager.add_alert("Water needed in Tambaram", urgency=85, location="Tambaram")
manager.add_alert("More water needed Tambaram", urgency=82, location="Tambaram")
manager.add_alert("Medical emergency Saidapet", urgency=95, location="Saidapet")
# ... more alerts

# Get display recommendations
recommendations = manager.get_display_recommendations()

print(f"Cognitive Load: {recommendations.cognitive_load_score}/100")
print(f"Alerts: {15} received → {recommendations.displayed_as} displayed")
print(f"Action: {recommendations.recommended_action}")
```

### Basic Normalization

```python
from text_normalizer import TextNormalizer

# Initialize normalizer
normalizer = TextNormalizer()

# Normalize text
text = "HEELLLOOO!!! 🔥 Check https://example.com"
clean_text = normalizer.normalize(text)
print(clean_text)  # Output: "hellloo check"

# Batch processing
texts = ["Text 1 🔥", "Text 2 😊", "Text 3!!!"]
clean_texts = normalizer.batch_normalize(texts)
```

### Advanced Normalization

```python
from advanced_normalizer import AdvancedNormalizer

# Initialize advanced normalizer
normalizer = AdvancedNormalizer()

# Basic method
clean_text = normalizer.advanced_normalize(text, method='basic')

# spaCy method with lemmatization
clean_text = normalizer.advanced_normalize(
    text, 
    method='spacy',
    use_lemmatization=True
)

# Hybrid method (recommended)
clean_text = normalizer.advanced_normalize(
    text,
    method='hybrid',
    remove_stopwords=True,
    use_lemmatization=True
)

# Extract named entities
entities = normalizer.extract_entities(text)
print(entities)  # {'ORG': ['Google'], 'GPE': ['London']}
```

### Custom Configuration

```python
# Fine-tune normalization
clean_text = normalizer.normalize(
    text,
    lowercase=True,
    remove_urls=True,
    remove_emojis=True,
    remove_special_chars=True,
    keep_punctuation=False,  # Remove all punctuation
    normalize_repeated=True,
    max_repetitions=1,  # Single character only
    normalize_unicode=True
)
```

### Rule-Based Information Extraction

```python
from rule_based_extractor import RuleBasedExtractor

# Initialize extractor
extractor = RuleBasedExtractor()

# Extract information from emergency message
message = "URGENT!!! Need 10 bottles of water near Central School. 5 families trapped!"
result = extractor.extract(message)

# Access extracted information
print(f"Urgency: {result.urgency_level}")  # 'critical'
print(f"Needs: {result.needs}")  # ['water', 'rescue']
print(f"Quantities: {result.quantities}")  # [('10', 'bottles', '...')]
print(f"Locations: {result.locations}")  # ['near Central School']

# Format result as readable string
print(extractor.format_result(result))

# Batch processing
messages = [
    "Need food for 20 people at City Hospital",
    "Trapped 2km from bridge. Need rescue now!",
    "Medical supplies needed urgently"
]
results = extractor.extract_batch(messages)
```

## API Reference

### TextNormalizer Class

#### Methods

- `normalize(text, **kwargs)` - Apply all normalization steps
- `remove_urls(text)` - Remove URLs and emails
- `remove_emojis(text)` - Remove emoji characters
- `remove_special_characters(text, keep_punctuation=True)` - Remove special chars
- `normalize_repeated_characters(text, max_repetitions=2)` - Normalize repetitions
- `normalize_whitespace(text)` - Trim and collapse spaces
- `normalize_unicode(text)` - Convert Unicode to ASCII
- `to_lowercase(text)` - Convert to lowercase
- `batch_normalize(texts, **kwargs)` - Process multiple texts

### AdvancedNormalizer Class

Extends `TextNormalizer` with additional methods:

- `advanced_normalize(text, method='hybrid', **kwargs)` - Advanced normalization
- `remove_stopwords(text)` - Remove English stopwords
- `lemmatize(text)` - NLTK lemmatization
- `stem(text)` - NLTK stemming
- `spacy_normalize(text, **kwargs)` - spaCy-based normalization
- `extract_entities(text)` - Extract named entities

### RuleBasedExtractor Class

Fast, explainable information extraction for emergency/disaster response:

- `extract(text, normalize=True)` - Extract all information (needs, quantities, locations, urgency)
- `extract_needs(text)` - Extract needs/requirements
- `extract_quantities(text)` - Extract quantities with units
- `extract_locations(text)` - Extract location information
- `classify_urgency(text)` - Classify urgency level
- `extract_batch(texts, normalize=True)` - Process multiple texts
- `format_result(result)` - Format extraction result as readable string

## Normalization Methods

| Method | Description | Libraries Used |
|--------|-------------|----------------|
| `basic` | Regex-based cleaning only | Built-in regex |
| `spacy` | Linguistic normalization | spaCy |
| `cleantext` | clean-text library | clean-text |
| `hybrid` | Best of all methods (recommended) | All available |

## Examples

### Example 1: Social Media Text

```python
text = "OMG!!! 😍😍 Check this out: https://bit.ly/xyz Soooo coooool!!!"
clean = normalizer.normalize(text)
# Output: "omg check this out soo coool"
```

### Example 2: Email Content

```python
text = "Contact us at support@example.com or visit www.example.com"
clean = normalizer.normalize(text)
# Output: "contact us at or visit"
```

### Example 3: NER Preprocessing

```python
text = "Apple Inc. is located in Cupertino, California."
clean = normalizer.advanced_normalize(text, method='spacy')
entities = normalizer.extract_entities(text)
# entities: {'ORG': ['Apple Inc.'], 'GPE': ['Cupertino', 'California']}
```

## Testing

Run the demonstration scripts:

```bash
# Basic normalization demo
python text_normalizer.py

# Advanced normalization demo
python advanced_normalizer.py
```

## Performance Tips

1. **Batch Processing** - Use `batch_normalize()` for multiple texts
2. **Method Selection** - Use `basic` for speed, `hybrid` for quality
3. **Disable Unused Features** - Set flags to `False` for faster processing
4. **Reuse Instances** - Create normalizer once, reuse for multiple texts

## Troubleshooting

### spaCy Model Not Found
```bash
python -m spacy download en_core_web_sm
```

### NLTK Data Missing
The system auto-downloads on first use. Manual download:
```python
import nltk
nltk.download('stopwords')
nltk.download('wordnet')
nltk.download('omw-1.4')
```

### Import Errors
Ensure all dependencies are installed:
```bash
pip install -r requirements.txt
```

## License

MIT License - Feel free to use in your projects!

## Contributing

Contributions welcome! Please submit pull requests or open issues for bugs and feature requests.
