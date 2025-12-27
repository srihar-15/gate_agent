from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from backend import StudyEngine
import os

app = FastAPI()
engine = StudyEngine()

# Mount static files (UI)
app.mount("/static", StaticFiles(directory="web"), name="static")

# Data Models
class PlanRequest(BaseModel):
    minutes: int

class SelectionModel(BaseModel):
    primary: dict
    revision: dict
    problem_solving: dict

class TestRequest(BaseModel):
    selection: SelectionModel

class SubmitRequest(BaseModel):
    selection: SelectionModel
    questions: str
    answers: str

# API Routes
@app.get("/")
def read_root():
    # Serve index.html entry
    return {"message": "Go to /static/index.html"}

@app.get("/api/topics")
def get_topics():
    return engine.select_topics()

@app.post("/api/plan")
def get_plan(req: PlanRequest):
    # We need to get current selection again or accept it from FE
    # Ideally FE calls /api/topics first, then sends selection here
    # But to keep it synced, we re-run verify or simpler:
    # Just let UI pass the selection it got from /topics
    # Check backend.py - generate_plan needs minutes + selection
    # We'll just re-calc selection for safety or accept from FE.
    # Let's accept from FE in next step. For now, let's re-select (stateless)
    selection = engine.select_topics()
    plan_text = engine.generate_plan(req.minutes, selection)
    return {"selection": selection, "plan": plan_text}

@app.post("/api/test/generate")
def generate_test(req: TestRequest):
    # Convert Pydantic model to dict for backend compatibility
    # Try model_dump (v2) or dict (v1)
    sel = req.selection.model_dump() if hasattr(req.selection, "model_dump") else req.selection.dict()
    questions = engine.generate_test(sel)
    return {"questions": questions}

@app.post("/api/test/submit")
def submit_test(req: SubmitRequest):
    sel = req.selection.model_dump() if hasattr(req.selection, "model_dump") else req.selection.dict()
    result = engine.evaluate_test(req.questions, req.answers, sel)
    return result

@app.get("/api/history")
def get_history():
    from database import get_db_connection
    conn = get_db_connection()
    logs = conn.execute('SELECT * FROM logs ORDER BY id DESC LIMIT 20').fetchall()
    conn.close()
    return [dict(row) for row in logs]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
