import io
import re
import pdfplumber
import nltk

# Ensure the required NLTK data is available for sentence tokenization
try:
    nltk.data.find('tokenizers/punkt')
    nltk.data.find('tokenizers/punkt_tab')
except LookupError:
    nltk.download('punkt', quiet=True)
    nltk.download('punkt_tab', quiet=True)

class NLPProcessor:
    @staticmethod
    def extract_text_from_pdf(pdf_bytes: bytes) -> str:
        """Extracts text from a PDF file using pdfplumber, preserving layout better than pypdf."""
        text_content = ""
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page in pdf.pages:
                extracted = page.extract_text()
                if extracted:
                    text_content += extracted + "\n"
        return text_content
        
    @staticmethod
    def preprocess_text(text: str) -> str:
        """
        Cleans and normalizes the text using pure NLP techniques.
        - Applies regex for basic cleaning.
        - Uses NLTK for Sentence Boundary Detection (SBD).
        - Reconstructs a clean narrative flow for the LLM context.
        """
        if not text:
            return ""
            
        # Remove noisy characters that often result from PDF extraction
        # Replace multiple spaces/newlines with a single space
        cleaned_text = re.sub(r'\s+', ' ', text)
        # Remove control characters
        cleaned_text = re.sub(r'[\x00-\x1F\x7F]', '', cleaned_text)
        cleaned_text = cleaned_text.strip()
        
        # Tokenize into sentences using NLTK
        sentences = nltk.tokenize.sent_tokenize(cleaned_text)
        
        # Rejoin sentences with a clear space
        # This gives Gemini a highly structured and clean input, reducing hallucination
        processed_text = " ".join(sentences)
        return processed_text
        
    @classmethod
    def process_pdf(cls, pdf_bytes: bytes) -> str:
        """Full text extraction and NLP preprocessing pipeline for a PDF."""
        raw_text = cls.extract_text_from_pdf(pdf_bytes)
        return cls.preprocess_text(raw_text)
        
    @classmethod
    def process_txt(cls, text_content: str) -> str:
        """Full NLP preprocessing pipeline for a basic text string."""
        return cls.preprocess_text(text_content)
