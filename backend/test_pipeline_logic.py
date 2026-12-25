from complete_pipeline import CompleteNERPipeline

def test_logic():
    pipeline = CompleteNERPipeline(use_llm=False)
    
    text = "I'm stuck in flood...water in my house... I need food. I'm thirsty. I'm in Thandalam"
    
    print(f"Testing input: '{text}'")
    
    result = pipeline.process(text)
    
    print(f"Extraction keys: {result['extraction'].keys()}")
    need = result['extraction']['need']
    # potentially different key name
    urgency = result['extraction']['urgency']['score']
    
    print(f"\n--- Result ---")
    print(f"Need: {need}")
    print(f"Urgency: {urgency}")
    
    if need.lower() == 'food':
        print("✅ PASS: Need is FOOD")
    else:
        print(f"❌ FAIL: Need is {need} (Expected: food)")
        
    if 60 <= urgency <= 75:
        print(f"✅ PASS: Urgency is {urgency} (Expected 60-75)")
    else:
        print(f"❌ FAIL: Urgency is {urgency} (Expected 60-75)")

if __name__ == "__main__":
    test_logic()
