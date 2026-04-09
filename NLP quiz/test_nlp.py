import asyncio
import io
import os
from nlp_processor import NLPProcessor

def test_nlp_extraction():
    # Test text
    test_text = "   This    is a test text. \n\n It has multiple lines\x00 and weird spaces. Let's see if NLTK sentences works.  "
    print("--- Testing TXT processing ---")
    processed_txt = NLPProcessor.process_txt(test_text)
    print("Processed:", repr(processed_txt))
    
    # We don't have a test PDF easily here, we could create a dummy one or just rely on the text one
    print("\n--- Testing PDF extraction logic (syntax check only at the moment) ---")
    print("Process PDF method exists:", hasattr(NLPProcessor, 'process_pdf'))
    
if __name__ == "__main__":
    test_nlp_extraction()
