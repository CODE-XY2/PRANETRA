"""Dispensary listings and facility metadata endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Facility, InventoryItem
from backend.services.medigrid import format_freshness

router = APIRouter(prefix="/api/dispensaries", tags=["Dispensaries"])


@router.get("")
def list_dispensaries(db: Session = Depends(get_db)):
    dispensaries = db.scalars(
        select(Facility)
        .where(Facility.facility_type == "dispensary")
        .order_by(Facility.name.asc())
    ).all()
    items = db.scalars(select(InventoryItem)).all()

    results = []
    for d in dispensaries:
        fac_items = [i for i in items if i.facility_id == d.id]
        fresh_lbl, _ = format_freshness(d.data_updated_at)
        results.append({
            "id": str(d.id),
            "code": d.code,
            "name": d.name,
            "city": d.city,
            "address": d.address,
            "phone": d.phone,
            "latitude": d.latitude,
            "longitude": d.longitude,
            "verification_status": d.verification_status,
            "data_freshness": fresh_lbl,
            "total_batches": len(fac_items),
            "valid_available_batches": len(
                [i for i in fac_items if i.stock_status != "out_of_stock" and i.expiry_status != "expired"]
            ),
        })
    return {"dispensaries": results}
