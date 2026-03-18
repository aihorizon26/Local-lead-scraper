import os
import uuid
import asyncio
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from loguru import logger

from agent.core import LeadScraperAgent

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ScrapeRequest(BaseModel):
    niche: str
    location: str
    search_radius_km: int = 20
    leads_per_run: int = 50

# Simple in-memory run tracker (for demo purposes)
# In production, use Redis or a DB
jobs = {}

def run_agent_job(job_id: str, req: ScrapeRequest):
    jobs[job_id]["status"] = "running"
    logger.info(f"Starting background job {job_id} for {req.niche} in {req.location}")
    try:
        config_overrides = {
            "target": {
                "niche": req.niche,
                "location": req.location,
                "search_radius_km": req.search_radius_km
            },
            "run": {
                "leads_per_run": req.leads_per_run
            }
        }
        agent = LeadScraperAgent(config_overrides=config_overrides)
        file_path = agent.run()
        jobs[job_id]["status"] = "completed"
        jobs[job_id]["file_path"] = file_path
        logger.info(f"Job {job_id} completed successfully.")
    except Exception as e:
        logger.error(f"Job {job_id} failed: {e}")
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["error"] = str(e)

@app.post("/api/scrape")
async def start_scraping(req: ScrapeRequest, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())
    jobs[job_id] = {"status": "pending", "file_path": None, "error": None}
    background_tasks.add_task(run_agent_job, job_id, req)
    return {"job_id": job_id, "message": "Scraping job started"}

@app.get("/api/status/{job_id}")
async def get_status(job_id: str):
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return jobs[job_id]

@app.get("/api/download/{job_id}")
async def download_csv(job_id: str):
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = jobs[job_id]
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail="Job is not completed yet")
        
    file_path = job["file_path"]
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found on disk")
        
    return FileResponse(path=file_path, filename=os.path.basename(file_path), media_type='text/csv')

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
