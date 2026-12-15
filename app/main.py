from fastapi import FastAPI

from app.accounts.api import router as accounts_router

app = FastAPI(title="PayLink API")
app.include_router(accounts_router)


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "paylink"}