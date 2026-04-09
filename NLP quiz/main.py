from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import io
import os
from typing import List
from nlp_processor import NLPProcessor
from engine import generate_quiz

app = FastAPI(title="AI Quiz Generator Engine")

# Ensure static directory exists
os.makedirs("static", exist_ok=True)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
async def read_root():
    # Redirect or serve index.html directly from static
    with open("static/index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.post("/api/generate")
async def api_generate_quiz(
    files: List[UploadFile] = File(...),
    question_count: int = Form(5),
    theory_pct: int = Form(50),
    coding_pct: int = Form(25),
    math_pct: int = Form(25)
):
    try:
        # Validate percentages
        if theory_pct + coding_pct + math_pct != 100:
            raise HTTPException(status_code=400, detail="Percentages must sum to 100")

        text_content_blocks = []
        
        # Extract and Preprocess Text using Pure NLP Pipeline for ALL files
        for file in files:
            if file.filename.endswith(".pdf"):
                pdf_bytes = await file.read()
                processed_text = NLPProcessor.process_pdf(pdf_bytes)
                text_content_blocks.append(processed_text)
            elif file.filename.endswith(".txt"):
                raw_text = (await file.read()).decode("utf-8")
                processed_text = NLPProcessor.process_txt(raw_text)
                text_content_blocks.append(processed_text)
            else:
                raise HTTPException(status_code=400, detail=f"File {file.filename} is not supported. Only PDF and TXT.")
        
        combined_text = "\n\n--- NEXT DOCUMENT ---\n\n".join(text_content_blocks)
        
        if not combined_text.strip():
            raise HTTPException(status_code=400, detail="Could not extract text from the provided files.")
            
        print(f"Extracted {len(combined_text)} characters from {len(files)} files.")
        
        # Generate Quiz using Engine
        quiz_data = generate_quiz(
            context=combined_text,
            question_count=question_count,
            theory_pct=theory_pct,
            coding_pct=coding_pct,
            math_pct=math_pct
        )
        
        return JSONResponse(content={"questions": quiz_data})
        
    except Exception as e:
        print(f"Error in /api/generate: {e}")
        # Return 500 but surface the actual error message to the client
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
