from fastapi import FastAPI

app = FastAPI(title="KeyDrop")


@app.get("/")
def root():
    return {"message": "KeyDrop is running"}