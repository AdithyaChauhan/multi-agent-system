"""A stand-in for a carrier's tracking API: where a parcel was last scanned.

It holds no dates (Phase 6): an order's dates live on the order row and are read with the app's one
clock, so a reply can't show a fixed date that has gone stale.
"""

from fastapi import FastAPI, HTTPException

app = FastAPI(title="Mock Carrier API")


TRACKING_DATA = {
    "TRK-9001": {
        "carrier": "FakeExpress",
        "status": "In Transit",
        "current_location": "Bengaluru Hub",
    },
    "TRK-9002": {
        "carrier": "FakeExpress",
        "status": "Delivered",
        "current_location": "Customer Address",
    },
    "TRK-9003": {
        "carrier": "FakeExpress",
        "status": "In Transit",
        "current_location": "Mumbai Sorting Facility",
    },
    "TRK-9004": {
        "carrier": "FakeExpress",
        "status": "Out for Delivery",
        "current_location": "Bengaluru Local Hub",
    },
    "TRK-9005": {
        "carrier": "FakeExpress",
        "status": "Delivered",
        "current_location": "Customer Address",
    },
    "TRK-1001": {
        "carrier": "FakeExpress",
        "status": "Delivered",
        "current_location": "Customer Address",
    },
    "TRK-1002": {
        "carrier": "FakeExpress",
        "status": "In Transit",
        "current_location": "Delhi Sorting Facility",
    },
    "TRK-1003": {
        "carrier": "FakeExpress",
        "status": "Out for Delivery",
        "current_location": "Bangalore Local Hub",
    },
    "TRK-1004": {
        "carrier": "FakeExpress",
        "status": "Delivered",
        "current_location": "Customer Address",
    },
    "TRK-1005": {
        "carrier": "FakeExpress",
        "status": "Cancelled",
        "current_location": "Warehouse",
    },
}


@app.get("/health")
def health():
    return {"status": "ok", "service": "mock-carrier-api"}


@app.get("/tracking/{tracking_id}")
def get_tracking(tracking_id: str):
    if tracking_id not in TRACKING_DATA:
        raise HTTPException(status_code=404, detail="Tracking ID not found")

    return {"tracking_id": tracking_id, **TRACKING_DATA[tracking_id]}
