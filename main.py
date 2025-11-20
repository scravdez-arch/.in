# main.py
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import requests
import time
import uvicorn

app = FastAPI(
    title="IRS EIN Lookup API",
    description="Free, fast, reliable lookup of US tax-exempt organizations by EIN",
    version="1.0.0",
    docs_url="/docs",
    redoc_url=None
)

class EINRequest(BaseModel):
    ein: str

class EINResponse(BaseModel):
    ein: str
    name: str
    city: str
    state: str
    dba: str | None = None
    types: str
    detail_url: str
    source: str = "IRS TEOS (apps.irs.gov)"

def fetch_irs_data(ein: str):
    url = "https://apps.irs.gov/prod-east/teos/searchAll/ein"
    params = {
        "ein": ein,
        "country": "US",
        "rows": "25",
        "page": "0",
        "sortBy": "name",
        "flow": "asc"
    }
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://apps.irs.gov/app/eos/",
    }

    for _ in range(5):
        try:
            r = requests.get(url, params=params, headers=headers, timeout=15)
            if r.status_code == 200:
                data = r.json()
                if data.get("items"):
                    org = data["items"][0]
                    name_encoded = org["name"].replace(" ", "%20")
                    detail_url = f"https://apps.irs.gov/app/eos/detailsPage?ein={org['ein']}&name={name_encoded}&city={org['city']}&state={org['state']}&countryAbbr=US&deductibility=1&dispatchMethod=selectResult"
                    return {
                        "ein": org["ein"],
                        "name": org["name"].strip(),
                        "city": org["city"],
                        "state": org["state"],
                        "dba": org.get("dba"),
                        "types": org["types"],
                        "detail_url": detail_url
                    }
        except:
            time.sleep(1)
    return None

@app.get("/")
def home():
    return {"message": "IRS EIN Lookup API is running! Use POST /lookup or visit /docs"}

@app.post("/lookup", response_model=EINResponse)
def lookup_ein(request: EINRequest):
    ein = request.ein.strip()
    if not (ein.isdigit() and len(ein) == 9):
        raise HTTPException(status_code=400, detail="EIN must be exactly 9 digits")

    result = fetch_irs_data(ein)
    if not result:
        raise HTTPException(status_code=404, detail="No organization found with this EIN")

    return JSONResponse(content=result)

# Health check for Render
@app.get("/health")
def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)
