from fastapi import FastAPI

app=FastAPI()

@app.get("/")
def status():
    return "Backend running successfully"