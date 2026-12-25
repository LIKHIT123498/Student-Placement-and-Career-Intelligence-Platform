from fastapi import FastAPI

app=FastAPI(title="Placement Platform")

@app.get("/")
def start():
    return "Backend Running"