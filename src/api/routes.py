from fastapi import FastAPI

app = FastAPI(
    title="Local IDP Pipeline API",
    description="API for document ingestion, classification, extraction, and validation.",
    version="1.0.0"
)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "local-idp-pipeline"
    }