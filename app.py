from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from typing import Optional
import shutil
import os
import io

# Import your existing PDF generation function
# Assuming csv_to_pdf_flashcard.py is in the same directory
from csv_to_pdf_flashcard import generate_flashcard_pdf

app = FastAPI()

# HTML form for file upload
UPLOAD_FORM_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Upload CSV for Flashcards</title>
</head>
<body>
    <h1>Create Flashcard PDF from CSV</h1>
    <form action="/generate-pdf/" method="post" enctype="multipart/form-data">
        <input type="file" name="file" accept=".csv">
        <input type="submit" value="Generate PDF">
    </form>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
async def read_root():
    return UPLOAD_FORM_HTML

@app.post("/generate-pdf/")
async def create_upload_file(file: UploadFile = File(...)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted.")

    # Create a temporary file to save the uploaded CSV
    temp_csv_path = f"temp_{file.filename}"
    try:
        with open(temp_csv_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Call your PDF generation function, which now returns BytesIO
        pdf_content_buffer = generate_flashcard_pdf(temp_csv_path)
        
        # Return the PDF as a StreamingResponse
        return StreamingResponse(pdf_content_buffer, media_type="application/pdf", headers={
            "Content-Disposition": f"attachment; filename=flashcards_{os.path.basename(file.filename).replace('.csv', '.pdf')}"
        })

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {e}")
    finally:
        # Clean up temporary files
        if os.path.exists(temp_csv_path):
            os.remove(temp_csv_path)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
