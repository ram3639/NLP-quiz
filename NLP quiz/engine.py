import os
import json
import time
import re
from google import genai
from google.genai import types
from google.genai.errors import APIError
from typing import Optional
from dotenv import load_dotenv
import json_repair
from pydantic import BaseModel, Field

class QuizQuestion(BaseModel):
    question: str = Field(description="The primary question text. Formatted primarily with Markdown (e.g., **bold**, *italics*, `inline code`). Use KaTeX/LaTeX delimiters ONLY for actual equations (e.g., $$ E = mc^2 $$). DO NOT use LaTeX for formatting text like \\textbf.")
    code_snippet: Optional[str] = Field(None, description="If the question refers to a specific block of code or an algorithm, place the raw code here. Leave as null/None if no code snippet is needed.")
    options: list[str] = Field(description="Exactly 4 highly plausible distractor options.")
    answer: str = Field(description="The correct option, matching EXACTLY one of the strings in the options array.")
    explanation: str = Field(description="A detailed explanation for why the answer is correct.")

load_dotenv()

# Configure the Gemini API Client
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY environment variable is not set.")

client = genai.Client(api_key=api_key)

SYSTEM_INSTRUCTION = """
You are an expert Educational Content Creator for University-level Engineering Students. Your task is to generate a challenging, high-quality quiz based STRICTLY on the provided context.

CONSTRAINTS:
1. ALL CONTENT should use standard Markdown for formatting. Use `$$ ... $$` for math equation blocks and `$` for inline math. Do NOT use LaTeX for non-math text formatting (e.g., use **bold** instead of \\textbf).
2. ESCAPING: Ensure strings and backslashes are properly escaped for valid JSON. Ensure code blocks are kept intact within the `code_snippet` field, separating them from the main question text.
4. DISTRIBUTION: Adhere to the requested percentages of Theoretical, Coding/Snippet, and Mathematical problems. If the text completely lacks context for one type, fall back to what is present, but try your best to synthesize the requested types.
5. OPTION FORMATTING: Do NOT prefix the options with letters like "A)", "B)", "C)", or "D)". Just provide the raw text string for each option. 
6. COMPLETENESS: You must generate EXACTLY the number of questions requested. DO NOT STOP EARLY under any circumstances. If you have generated fewer than the requested number, KEEP GENERATING until the exact count is reached.
"""

generation_config = types.GenerateContentConfig(
    temperature=0.2, # Lower temperature for strictly validating json
    top_p=0.95,
    top_k=40,
    max_output_tokens=8192,
    response_mime_type="application/json",
    response_schema=list[QuizQuestion],
    system_instruction=SYSTEM_INSTRUCTION,
)

def _clean_json_response(text: str) -> str:
    """Provides a baseline cleanup before json_repair takes over."""
    text = text.strip()
    if text.startswith("```json"):
        text = text[7:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()
    
    # We remove the aggressive backslash regex here because `json_repair` 
    # handles invalid \escapes like `\e` or `\m` automatically by escaping 
    # them or ignoring them based on JSON standards.
    return text

def generate_quiz(context: str, question_count: int, theory_pct: int, coding_pct: int, math_pct: int) -> list:
    """
    Generates a quiz using Gemini based on the given context.
    Generates in batches to explicitly avoid hitting output token limits (FinishReason.MAX_TOKENS).
    Retries up to 3 times on 503 UNAVAILABLE errors.
    """
    all_questions = []
    questions_needed = question_count
    batch_size = 10  # Generating max 10 at a time prevents the 8192 token limit
    
    max_retries = 3
    base_delay = 2

    while questions_needed > 0:
        current_request_count = min(batch_size, questions_needed)
        
        prompt = f"""
        Context Material:
        {context}
        
        Task:
        Generate EXACTLY {current_request_count} distinct questions based on the Context Material.
        This is a strict requirement. Your final output must be a JSON array containing exactly {current_request_count} question objects. Do NOT output a different number of questions.
        
        CRITICAL INSTRUCTION FOR SHORT CONTEXT: If the Context Material is too short to produce {current_request_count} unique questions, you MUST extrapolate. Generate related conceptual, theoretical, or math questions covering the broader topics found in the text. You must reach the EXACT count of {current_request_count} questions.
        
        Target Distribution for this batch (approximate):
        - Theoretical Questions: {theory_pct}%
        - Coding / Code Snippet Questions: {coding_pct}%
        - Mathematical / Calculation Problems: {math_pct}%
        
        Ensure the output strictly follows the JSON array format defined in your instructions. Do not include markdown code blocks.
        """
        
        batch_success = False
        for attempt in range(max_retries):
            try:
                response = client.models.generate_content(
                    model='gemini-2.5-flash',
                    contents=prompt,
                    config=generation_config
                )
                
                cleaned_text = _clean_json_response(response.text)
                parsed_json = json_repair.loads(cleaned_text)
                
                if isinstance(parsed_json, dict) and len(parsed_json) == 1:
                    key = list(parsed_json.keys())[0]
                    if isinstance(parsed_json[key], list):
                        parsed_json = parsed_json[key]
                
                if not isinstance(parsed_json, list):
                    raise ValueError("Parsed JSON is not a list. The LLM format was completely wrong.")
                
                if not parsed_json:
                    print("Model returned empty list, skipping batch to avoid infinite loop.")
                    batch_success = True 
                    break
                    
                all_questions.extend(parsed_json)
                questions_needed -= len(parsed_json)
                batch_success = True
                break
                
            except APIError as e:
                if "503" in str(e) or "UNAVAILABLE" in str(e).upper():
                    if attempt < max_retries - 1:
                        sleep_time = base_delay * (2 ** attempt)
                        print(f"Gemini API 503 error. Retrying in {sleep_time} seconds (Attempt {attempt + 1}/{max_retries})...")
                        time.sleep(sleep_time)
                    else:
                        print(f"Failed to generate quiz after {max_retries} attempts due to Gemini availability.")
                        raise e
                else:
                    raise e
            except json.JSONDecodeError as e:
                print(f"JSON Decode Error. Raw response:\n{response.text}")
                raise ValueError(f"Failed to parse LLM output as JSON: {str(e)}")
            except Exception as e:
                print(f"Error generating quiz batch: {e}")
                raise e
                
        # If all retries failed for a batch and we broke out, stop overall generation to avoid looping infinitely
        if not batch_success:
            print("Failed to generate a batch successfully, stopping early.")
            break

    # Return exactly the requested count by truncating any minor overflows
    return all_questions[:question_count]
