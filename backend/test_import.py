
try:
    from text_normalizer import TextNormalizer
    tn = TextNormalizer()
    text = "Check http://example.com for info!!! 😊 Soooo coooool"
    normalized = tn.normalize(text)
    print(f"Original: '{text}'")
    print(f"Normalized: '{normalized}'")
    print("SUCCESS: TextNormalizer imported and ran.")
except Exception as e:
    print(f"FAILURE: {e}")
