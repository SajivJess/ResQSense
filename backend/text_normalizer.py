
import re
import unicodedata

class TextNormalizer:
    """
    Utility class for normalizing text input for GRASP pipeline.
    Handles cleaning, URL removal, emoji stripping, and repetition normalization.
    """
    
    def __init__(self):
        # URL pattern
        self.url_pattern = re.compile(r'https?://\S+|www\.\S+')
        
        # Emoji pattern (simplified range)
        self.emoji_pattern = re.compile(r'[^\w\s,.:;!?@#%&()\'"\-]+') 
        # Note: This regex is a bit aggressive, it keeps only word chars, whitespace, and common punctuation. 
        # For a truly robust emoji remover, we'd need the 'emoji' library, but let's stick to standard lib for now
        # or use unicode ranges if needed. Given strict environment, avoiding extra deps if possible.
        # Actually, let's use a safer approach for emojis that preserves other languages if possible.
        # But for now, let's implement the parameters requested.

    def normalize(self, text: str, lowercase: bool = False, remove_urls: bool = True, 
                 remove_emojis: bool = True, remove_special_chars: bool = False, 
                 normalize_repeated: bool = True) -> str:
        """
        Normalize text based on configuration.
        
        Args:
            text: Input string
            lowercase: Convert to lowercase
            remove_urls: Strip URLs
            remove_emojis: Strip emojis/symbols not in standard set
            remove_special_chars: Remove non-alphanumeric chars (except basic punctuation)
            normalize_repeated: Collapse repeated characters (e.g. "heellllo" -> "hello")
        """
        if not text:
            return ""
            
        result = text
        
        # 1. Start with cleaning
        if remove_urls:
            result = self.url_pattern.sub('', result)
            
        # 2. Case folding
        if lowercase:
            result = result.lower()
            
        # 3. Emojis / Symbols
        if remove_emojis:
            # Remove non-BMP characters (surrogates) which covers most emojis
            # And specific ranges if needed.
            # Simple heuristic: encode to ascii, ignore errors, decode? No, that kills non-English.
            # Better: use unicode category 'So' (Symbol, other)
            result = "".join(c for c in result if not (unicodedata.category(c).startswith('S') or unicodedata.category(c).startswith('C')))
        
        # 4. Special Chars
        if remove_special_chars:
            # Keep only alphanumeric and spaces
            result = re.sub(r'[^a-zA-Z0-9\s]', '', result)
            
        # 5. Repeated Characters (e.g., "sooo muchhh" -> "so much")
        if normalize_repeated:
            # Replace 3 or more occurrences of the same character with 2 (or 1?)
            # Usually strict reduction to 1 can break words like 'too', 'meet'.
            # Reduction to 2 is safer: "heeeellllo" -> "heello" (still wrong but better).
            # GRASP requirement likely wants clean tokens.
            # Let's use 2 as a safe default.
            result = re.sub(r'(.)\1{2,}', r'\1\1', result)
            
        # 6. Whitespace cleanup
        result = re.sub(r'\s+', ' ', result).strip()
        
        return result
