# GRASP Intelligence Layer - Quick Start Guide

## 🎯 What Makes This Special?

You've built **situation-level intelligence**, not just text processing:

1. **Urgency Volatility** - Messages escalate over time
2. **Silent Area Detection** - Flags suspiciously quiet high-risk zones  
3. **Cognitive Load Control** - Protects dispatcher from overwhelm

## 🚀 Running the Demos

### Option 1: Full Intelligence Demo (Recommended)

Shows all three innovations working independently and together:

```bash
python intelligence_demo.py
```

**What you'll see:**
- ⚡ Urgency escalation from repeated messages
- 🔍 Silent area detection (Pallavaram gets flagged)
- 🎯 Alert clustering to prevent overload
- 🔗 All three systems integrated

---

### Option 2: Complete Pipeline Demo

Shows the full 8-stage pipeline with real emergency scenarios:

```bash
python complete_pipeline.py
```

**What you'll see:**
- Messages processed through all 8 stages
- Volatility boosts applied to repeated distress
- Silent areas flagged for verification
- Dispatcher load management active
- Complete situation intelligence export

---

### Option 3: Example Usage (Original Features)

Shows basic NER and extraction:

```bash
python example_usage.py
```

---

## 📊 Key Output Files

After running demos, check these files:

- `intelligence_pipeline_results.json` - Complete batch results with intelligence
- `complete_pipeline_results.json` - Individual message extractions (legacy)

## 🎤 Elevator Pitch to Judges

> "Once core extraction was stable, we shifted from **message-level NLP** to **situation-level intelligence**, introducing:
> 
> - **Temporal escalation** (urgency volatility)
> - **Silence-aware risk detection** (negative signal awareness)  
> - **Dispatcher cognitive load control** (decision friction management)
> 
> This transforms GRASP from a text tool into a complete disaster intelligence system that reasons about patterns, gaps, and human performance."

## 🧠 What Each Module Does

### Module 1: `urgency_volatility.py`
**Problem:** Static urgency scoring misses temporal context  
**Solution:** Same message text gets escalated if:
- Repeated from same sender/area
- Unresolved for 30+ minutes
- Severity keywords increase
- No resources assigned yet

**Impact:** Critical situations don't get lost in noise

---

### Module 2: `silent_area_monitor.py`
**Problem:** Quiet areas assumed safe, resources go to "loud" areas only  
**Solution:** Track expected vs actual message density per area
- High-risk + zero messages = flag for verification
- Could indicate communication breakdown
- Prevents allocation bias

**Impact:** Discover hidden emergencies

---

### Module 3: `dispatcher_load_manager.py`
**Problem:** Too many alerts = decision paralysis  
**Solution:** Intelligent clustering and load monitoring
- Similar alerts merged (15 → 5 clusters)
- Cognitive load scored 0-100
- Caps critical alerts to manageable levels

**Impact:** Humans make better decisions

---

## 🔗 Integration Architecture

```
Message Input
    ↓
┌─────────────────────────────────────────┐
│ EXTRACTION LAYER                         │
│ 1. Normalization                        │
│ 2. Rule-Based Extraction                │
│ 3. LLM Refinement (optional)            │
│ 4. Fallback Logic                       │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ INTELLIGENCE LAYER (New!)               │
│ 5. Urgency Volatility Engine ⚡         │
│ 6. Silent Area Monitor 🔍               │
│ 7. Dispatcher Load Manager 🎯           │
└─────────────────────────────────────────┘
    ↓
Final Output: Situation-Aware Intelligence
```

---

## 📈 Example Results

### Before Intelligence Layer:
```
Message: "Need water in Tambaram"
Urgency: 45
Action: Normal priority
```

### After Intelligence Layer (30 minutes later, same sender):
```
Message: "Still need water in Tambaram"
Base Urgency: 50
Volatility Boost: +25
Final Urgency: 75 (HIGH)
Reason: "Repeated unresolved distress from same area within 30 minutes"
Contributing Factors:
  • Repeated distress from same area (3 times)
  • Unresolved for 35 minutes
  • No resources assigned yet
```

---

## 🏆 Why Judges Will Love This

### Technical Excellence
✅ Addresses real-world control room challenges  
✅ No external APIs required (works with your data)  
✅ Explainable at every step  
✅ Temporal and spatial reasoning  
✅ Human-AI collaboration focus  

### Innovation
✅ Negative signal detection (rare in hackathons)  
✅ Cognitive load management (very rare)  
✅ Systems thinking, not just ML  
✅ Production-ready patterns  

### Impact
✅ Prevents missed critical situations  
✅ Reduces dispatcher burnout  
✅ Optimizes resource allocation  
✅ Discovers hidden emergencies  

---

## 🔧 Customization

### Adjust Escalation Sensitivity
```python
engine = UrgencyVolatilityEngine(
    repeat_window_minutes=30,      # Time window for repeats
    unresolved_threshold_minutes=60,  # When to escalate
    max_volatility_boost=40.0      # Maximum boost
)
```

### Configure Area Profiles
```python
monitor = SilentAreaMonitor()
monitor.add_area_profile(
    area_name="MyCity",
    hazard_level="high",           # low, medium, high, critical
    population_density="high",
    expected_reports_per_hour=5.0
)
```

### Tune Dispatcher Capacity
```python
manager = DispatcherLoadManager(
    max_concurrent_critical=3,     # Max critical alerts shown
    max_concurrent_high=8,         # Max high priority
    similarity_threshold=0.7       # Clustering sensitivity
)
```

---

## 📚 File Structure

```
GRASP/
├── Intelligence Layer (NEW!)
│   ├── urgency_volatility.py      # Temporal escalation
│   ├── silent_area_monitor.py     # Negative signal detection
│   ├── dispatcher_load_manager.py # Cognitive load control
│   └── intelligence_demo.py       # Comprehensive demo
│
├── Core Pipeline
│   ├── complete_pipeline.py       # Integrated 8-stage pipeline
│   ├── text_normalizer.py         # Basic cleaning
│   ├── advanced_normalizer.py     # NLP libraries
│   ├── rule_based_extractor.py    # Fast extraction
│   ├── llm_refiner.py             # Gemini API reasoning
│   ├── fallback_handler.py        # Uncertainty handling
│   └── ner_pipeline.py            # Legacy pipeline
│
├── Demos & Examples
│   ├── intelligence_demo.py       # ⭐ Run this first!
│   ├── example_usage.py           # Basic examples
│   └── README.md                  # Documentation
│
└── Configuration
    └── requirements.txt           # Dependencies
```

---

## 🎓 Learning Path

1. **Start here:** Run `intelligence_demo.py` to see innovations
2. **Deep dive:** Run `complete_pipeline.py` for full integration
3. **Explore:** Read through module source code (well-commented)
4. **Customize:** Adjust thresholds for your use case
5. **Extend:** Add your own intelligence rules

---

## 💡 Pro Tips for Presentation

### For Technical Judges
- Emphasize **explainability** - every decision has reasoning
- Show **code architecture** - clean, modular, production-ready
- Highlight **temporal reasoning** - not just bag-of-words NLP

### For Domain Experts (Emergency Response)
- Stress **cognitive load** - protecting human decision makers
- Show **silent area detection** - finding hidden problems
- Demonstrate **escalation logic** - urgent situations surfaced

### For General Audience
- Use **visual demos** - before/after comparisons
- Tell **story**: "Same message, different times, different urgency"
- Emphasize **real impact** - lives saved, burnout prevented

---

## 🐛 Troubleshooting

### Import Errors
```bash
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### No Escalation Happening
- Check timestamps are properly incremented
- Ensure same sender_id or location used
- Verify repeat_window_minutes isn't too short

### Silent Areas Not Flagged
- Set hazard contexts: `monitor.set_hazard_context(area, "hazard")`
- Record enough messages from other areas for comparison
- Check expected_reports_per_hour in area profiles

---

## 🤝 Support

Questions? Check:
1. Module docstrings (comprehensive)
2. `intelligence_demo.py` (shows all features)
3. `README.md` (full documentation)

---

**Built with ❤️ for emergency responders and disaster relief coordination**
