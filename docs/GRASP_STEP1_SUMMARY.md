# GRASP Step 1: Rule-Based Extraction with Epistemic Honesty

**Implementation Date**: Current Session  
**Philosophy**: Precision > Completeness | Explainability > Accuracy Hype | Escalation > Pretending  
**File**: [rule_based_extractor.py](rule_based_extractor.py)  

---

## 🎯 Core Design Principles

### 1. **Never Extract Without Confidence**
Every entity claim includes a confidence score (0.0-1.0):
- **0.85** - Exact dictionary match
- **0.75** - Regex pattern match  
- **0.65** - Proximity pattern (requires escalation)
- **0.55** - Fuzzy/implied (requires escalation)

### 2. **Never Claim Confidence Without Reasoning**
Every extraction includes:
```python
EntityClaim(
    type=EntityType.NEED,
    value="rescue",
    confidence=0.85,
    reason="Exact match: 'trapped' found in NEED dictionary",
    evidence=['trapped'],
    requires_escalation=False
)
```

### 3. **Admit Uncertainty Early**
Escalation criteria trigger Layer 2 (LLM):
- Confidence < 0.70
- Vague location patterns ("near", "around")
- Implied quantities ("family", "several")
- Vulnerable groups present (priority)
- Conflicting urgency cues

### 4. **No Inference at Step 1**
❌ **DON'T**: "family" → extract "4 people"  
✅ **DO**: "family" → mark as `implied: family` with confidence 0.55, escalate to LLM

---

## 📊 Entity Types (Orthogonal)

| Entity Type | Examples | Purpose |
|------------|----------|---------|
| **NEED** | rescue, medical, water, food, shelter | What is required |
| **QUANTITY** | "5 people", "10 liters", "implied: family" | How much/many |
| **LOCATION** | "near bridge", "Tambaram", "in building" | Where |
| **URGENCY_CUE** | critical, high, medium, low | Temporal signals |
| **VULNERABLE_GROUP** | child, elderly, pregnant, disabled | Priority groups |
| **TIME_CUE** | "since morning", "hours ago", "yesterday" | Temporal context |

**Note**: Urgency cues are extracted as signals, not final urgency levels. Urgency scoring happens later in the pipeline.

---

## ✅ Test Results

### Test 1: High Confidence (No Escalation)
**Input**: "Need water urgently. 5 people trapped near the old bridge."

**Extracted**:
- NEED: rescue (0.85) - "trapped" match
- QUANTITY: 5 people (0.75) - explicit numeric
- LOCATION: near the old bridge (0.75) - landmark pattern
- URGENCY_CUE: high (0.85) - "urgent"

**Overall Confidence**: 0.81  
**Escalation**: ❌ NO - High confidence, use results directly

---

### Test 2: Vulnerable Group (Escalate)
**Input**: "Child stuck in building. Need rescue immediately."

**Extracted**:
- NEED: rescue (0.85)
- LOCATION: in building (0.75)
- URGENCY_CUE: critical (0.85) - "immediate"
- VULNERABLE_GROUP: child (0.85) ⚠️

**Overall Confidence**: 0.83  
**Escalation**: ✅ YES - Vulnerable group detected (priority)

---

### Test 3: Implied Quantity (Escalate)
**Input**: "Family stranded somewhere near the market area."

**Extracted**:
- NEED: rescue (0.85) - "stranded"
- QUANTITY: implied: family (0.55) ⚠️ - needs inference
- LOCATION: near the market area (0.75)

**Overall Confidence**: 0.72  
**Escalation**: ✅ YES - Low confidence entity (implied quantity)

---

### Test 4: Conflicting Urgency (Escalate)
**Input**: "Urgent help needed when available near Tambaram."

**Extracted**:
- LOCATION: near Tambaram (0.65) ⚠️ - vague pattern
- URGENCY_CUE: high (0.85) - "urgent"
- URGENCY_CUE: low (0.85) - "when available"

**Overall Confidence**: 0.80  
**Escalation**: ✅ YES - Vague location + conflicting cues

---

## 🔧 Key Improvements Over Old Version

| Aspect | Old Version | GRASP Step 1 |
|--------|------------|--------------|
| **Confidence** | None | 0.0-1.0 with reasoning |
| **Reasoning** | None | Every extraction explained |
| **Escalation** | None | 6 criteria with flags |
| **Vulnerable Groups** | Missing | Mandatory detection |
| **Inference** | Yes (family → 4) | No (escalate instead) |
| **False Positives** | High ("Need" as location) | Low (context-aware) |
| **Urgency Output** | String level | Separate cues (computed later) |

---

## 🚀 Next Steps (Integration)

### 1. Update `complete_pipeline.py`
```python
# Accept new EntityClaim format
rule_result = rule_extractor.extract(normalized_text)

# Check escalation flag
if rule_result.escalation_required:
    llm_result = llm_refiner.extract(
        text, 
        context=rule_result.entities  # Pass EntityClaim list
    )
```

### 2. Update `llm_refiner.py`
```python
def extract(self, text: str, context: List[EntityClaim] = None):
    """
    Layer 2: LLM reasoning with Step 1 context.
    
    Args:
        text: Input message
        context: EntityClaim list from Step 1 (what we know, what's uncertain)
    """
    # LLM sees Step 1 extractions + confidence + reasoning
    # Can infer quantities, resolve locations, prioritize vulnerable groups
```

### 3. Test Full Pipeline
- Test with Step 1 high confidence → use directly
- Test with Step 1 escalation → LLM refinement → fallback safety

---

## 📝 Philosophical Alignment

| Principle | Implementation |
|-----------|----------------|
| **Precision > Completeness** | Extract only high-confidence entities, escalate rest |
| **Explainability > Accuracy** | Every extraction includes reason + evidence |
| **Escalation > Pretending** | Admit uncertainty early with escalation flag |
| **Honesty > Coverage** | "Don't know" is better than "probably wrong" |

---

## 🎓 Lessons Learned

1. **Context matters**: "old bridge" ≠ elderly person
2. **Capitalization isn't enough**: "Need" isn't always a location
3. **Confidence without reasoning is useless**: Users must know WHY we believe something
4. **Escalation is not failure**: It's honesty about uncertainty
5. **Layer separation is critical**: Don't infer at Step 1, that's Layer 2's job

---

**Status**: ✅ GRASP Step 1 Complete and Tested  
**Next**: Integrate with complete_pipeline.py and llm_refiner.py
