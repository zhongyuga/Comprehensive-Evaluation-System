import uvicorn

if __name__ == "__main__":
    uvicorn.run("main:app", host="39.96.22.78", port=8000, reload=True)