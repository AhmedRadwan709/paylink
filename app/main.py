from fastapi import FastAPI

app = FastAPI(title="PayLink API")

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "paylink"}
