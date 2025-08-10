from fastapi import FastAPI, BackgroundTasks, HTTPException, UploadFile, File
from fastapi.responses import JSONResponse, FileResponse
from datetime import date
import logging
from .tasks.tasks import generate_period_reports
from .signer import verify_file_pycrypto
from .config import settings
from .cli import init_db, seed_demo
from .db import get_db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("api")

app = FastAPI(title="Tax Reporting API", version="1.0.0")

@app.on_event("startup")
def startup():
    settings.reports_path.mkdir(exist_ok=True)

@app.get("/")
def root():
    return {"message": "Tax Reporting Automation API"}

@app.post("/reports/generate")
def generate_reports(start: date, end: date):
    task = generate_period_reports.delay(start.isoformat(), end.isoformat())
    return JSONResponse({"task_id": task.id, "message": "Report generation started"}, status_code=202)

@app.get("/reports/status/{task_id}")
def get_status(task_id: str):
    task = generate_period_reports.AsyncResult(task_id)
    response = {"task_id": task_id, "status": task.status}
    if task.ready():
        response["result"] = task.result
        if task.failed():
            response["error"] = str(task.result)
    return response

@app.get("/reports/download")
def download_report(file_path: str):
    if not file_path.startswith(str(settings.reports_path)):
        raise HTTPException(status_code=403, detail="Access denied")
    return FileResponse(file_path)

@app.post("/reports/verify")
async def verify_report(file: UploadFile = File(...), signature: UploadFile = File(...)):
    file_data = await file.read()
    sig_data = await signature.read()
    
    with open("temp_file", "wb") as f:
        f.write(file_data)
    with open("temp_sig", "wb") as f:
        f.write(sig_data)
    
    is_valid = verify_file_pycrypto("temp_file", "temp_sig")
    return {"valid": is_valid}

@app.post("/admin/init-db")
def admin_init_db():
    init_db()
    return {"message": "Database initialized"}

@app.post("/admin/seed-demo")
def admin_seed_demo():
    seed_demo()
    return {"message": "Demo data seeded"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)