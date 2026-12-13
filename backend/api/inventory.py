"""Dispensary inventory CRUD, automatic expiry classification, and stock movement log (/api/inventory)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.core.audit import record_audit_log
from backend.core.deps import get_client_ip, require_roles
from backend.database import get_db
from backend.models import Facility, InventoryItem, StockMovement, User
from backend.schemas.platform import InventoryItemCreate, InventoryItemUpdate
from backend.services.compliance_service import mark_facility_verified_update
from backend.services.medigrid import format_freshness
from backend.services.seed_service import classify_expiry, classify_stock

router = APIRouter(prefix="/api/inventory", tags=["Inventory"])


def _serialize_item(item: InventoryItem) -> dict:
    fresh_lbl, _ = format_freshness(item.last_updated_at)
    exp_status = classify_expiry(item.expiry_date)
    stk_status = classify_stock(item.quantity, item.reorder_threshold)
    return {
        "id": str(item.id),
        "facility_id": str(item.facility_id),
        "facility_name": item.facility.name if item.facility else None,
        "medicine_name": item.medicine_name,
        "generic_name": item.generic_name,
        "category": item.category,
        "batch_lot_number": item.batch_lot_number,
        "quantity": item.quantity,
        "unit": item.unit,
        "reorder_threshold": item.reorder_threshold,
        "expiry_date": item.expiry_date.isoformat(),
        "stock_status": stk_status,
        "expiry_status": exp_status,
        "eligible_for_supply_transfer": exp_status != "expired" and item.quantity > 0,
        "verification_status": item.verification_status,
        "last_updated_at": item.last_updated_at.isoformat(),
        "freshness": fresh_lbl,
    }


@router.get("")
def list_inventory(
    search: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    expiry_status: Optional[str] = Query(default=None),
    stock_status: Optional[str] = Query(default=None),
    current_user: User = Depends(require_roles("dispensary", "hospital")),
    db: Session = Depends(get_db),
):
    """Dispensary operators see detailed batch stock for their facility; hospitals see summary non-expired availability only."""
    stmt = select(InventoryItem).options(joinedload(InventoryItem.facility))
    if current_user.role == "dispensary":
        if not current_user.facility_id:
            return {"items": []}
        stmt = stmt.where(InventoryItem.facility_id == current_user.facility_id)
    else:
        # Hospitals should not browse expired stock as transferable supply
        stmt = stmt.where(InventoryItem.expiry_status != "expired")

    rows = db.scalars(stmt.order_by(InventoryItem.expiry_date.asc(), InventoryItem.medicine_name.asc())).all()
    results = []
    for item in rows:
        item.expiry_status = classify_expiry(item.expiry_date)
        item.stock_status = classify_stock(item.quantity, item.reorder_threshold)
        if search and search.lower() not in item.medicine_name.lower() and search.lower() not in item.generic_name.lower():
            continue
        if category and category.lower() != item.category.lower():
            continue
        if expiry_status and item.expiry_status != expiry_status:
            continue
        if stock_status and item.stock_status != stock_status:
            continue
        serialized = _serialize_item(item)
        if current_user.role == "hospital":
            # Restrict exact raw batch lot details for external facilities per privacy/role boundaries
            serialized["batch_lot_number"] = "Verified via Dispensary Review"
        results.append(serialized)
    return {"count": len(results), "items": results}


@router.get("/movements")
def list_stock_movements(
    current_user: User = Depends(require_roles("dispensary")),
    db: Session = Depends(get_db),
):
    if not current_user.facility_id:
        return {"movements": []}
    rows = db.scalars(
        select(StockMovement)
        .where(StockMovement.facility_id == current_user.facility_id)
        .options(joinedload(StockMovement.inventory_item))
        .order_by(StockMovement.created_at.desc())
        .limit(50)
    ).all()
    return {
        "movements": [
            {
                "id": str(m.id),
                "medicine_name": m.inventory_item.medicine_name if m.inventory_item else "Item",
                "batch_lot_number": m.inventory_item.batch_lot_number if m.inventory_item else "",
                "movement_type": m.movement_type,
                "quantity_delta": m.quantity_delta,
                "quantity_after": m.quantity_after,
                "notes": m.notes,
                "created_at": m.created_at.isoformat(),
            }
            for m in rows
        ]
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def add_inventory_item(
    payload: InventoryItemCreate,
    request: Request,
    current_user: User = Depends(require_roles("dispensary")),
    db: Session = Depends(get_db),
):
    if not current_user.facility_id:
        raise HTTPException(status_code=403, detail="Dispensary account must belong to a dispensary facility.")

    duplicate = db.scalar(
        select(InventoryItem).where(
            InventoryItem.facility_id == current_user.facility_id,
            InventoryItem.medicine_name == payload.medicine_name.strip(),
            InventoryItem.batch_lot_number == payload.batch_lot_number.strip(),
        )
    )
    if duplicate:
        raise HTTPException(status_code=409, detail="This medicine + batch/lot already exists at your dispensary.")

    now = datetime.now(timezone.utc)
    exp_status = classify_expiry(payload.expiry_date)
    stk_status = classify_stock(payload.quantity, payload.reorder_threshold)

    item = InventoryItem(
        facility_id=current_user.facility_id,
        medicine_name=payload.medicine_name.strip(),
        generic_name=payload.generic_name.strip(),
        category=payload.category.strip(),
        batch_lot_number=payload.batch_lot_number.strip(),
        quantity=payload.quantity,
        unit=payload.unit.strip(),
        reorder_threshold=payload.reorder_threshold,
        expiry_date=payload.expiry_date,
        stock_status=stk_status,
        expiry_status=exp_status,
        verification_status=payload.verification_status,
        last_updated_at=now,
        updated_by_user_id=current_user.id,
    )
    db.add(item)
    db.flush()

    db.add(
        StockMovement(
            inventory_item_id=item.id,
            facility_id=current_user.facility_id,
            movement_type="expired_quarantine" if exp_status == "expired" else "restock",
            quantity_delta=payload.quantity,
            quantity_after=payload.quantity,
            reference_type="manual_add",
            notes="Added batch via Dispensary Inventory UI",
            performed_by_user_id=current_user.id,
        )
    )
    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="INVENTORY_ITEM_ADDED",
        resource_type="inventory_item",
        resource_id=str(item.id),
        details={"medicine": item.medicine_name, "lot": item.batch_lot_number, "qty": item.quantity},
        ip_address=get_client_ip(request),
    )
    if payload.verification_status == "verified":
        fac = db.get(Facility, current_user.facility_id)
        if fac:
            mark_facility_verified_update(
                db,
                fac=fac,
                actor_user=current_user,
                verification_status="verified",
                ip_address=get_client_ip(request),
            )
    db.commit()
    hydrated = db.scalar(
        select(InventoryItem).where(InventoryItem.id == item.id).options(joinedload(InventoryItem.facility))
    )
    return {"message": f"Added {item.medicine_name} ({item.batch_lot_number}).", "item": _serialize_item(hydrated)}


@router.patch("/{item_id}")
def update_inventory_item(
    item_id: uuid.UUID,
    payload: InventoryItemUpdate,
    request: Request,
    current_user: User = Depends(require_roles("dispensary")),
    db: Session = Depends(get_db),
):
    item = db.scalar(
        select(InventoryItem).where(InventoryItem.id == item_id).options(joinedload(InventoryItem.facility))
    )
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found.")
    if item.facility_id != current_user.facility_id:
        raise HTTPException(status_code=403, detail="Unauthorized to edit another dispensary's inventory.")

    old_qty = item.quantity
    now = datetime.now(timezone.utc)
    if payload.medicine_name is not None:
        item.medicine_name = payload.medicine_name.strip()
    if payload.generic_name is not None:
        item.generic_name = payload.generic_name.strip()
    if payload.category is not None:
        item.category = payload.category.strip()
    if payload.unit is not None:
        item.unit = payload.unit.strip()
    if payload.reorder_threshold is not None:
        item.reorder_threshold = payload.reorder_threshold
    if payload.expiry_date is not None:
        item.expiry_date = payload.expiry_date
    if payload.verification_status is not None:
        item.verification_status = payload.verification_status
    if payload.quantity is not None:
        item.quantity = payload.quantity

    item.expiry_status = classify_expiry(item.expiry_date)
    item.stock_status = classify_stock(item.quantity, item.reorder_threshold)
    item.last_updated_at = now
    item.updated_by_user_id = current_user.id

    if payload.quantity is not None and payload.quantity != old_qty:
        delta = payload.quantity - old_qty
        db.add(
            StockMovement(
                inventory_item_id=item.id,
                facility_id=item.facility_id,
                movement_type="restock" if delta > 0 else "adjustment",
                quantity_delta=delta,
                quantity_after=item.quantity,
                reference_type="manual_update",
                notes=payload.adjustment_reason or "Manual stock adjustment",
                performed_by_user_id=current_user.id,
            )
        )

    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="INVENTORY_ITEM_UPDATED",
        resource_type="inventory_item",
        resource_id=str(item.id),
        details={"old_qty": old_qty, "new_qty": item.quantity},
        ip_address=get_client_ip(request),
    )
    if item.verification_status == "verified":
        fac = db.get(Facility, item.facility_id)
        if fac:
            mark_facility_verified_update(
                db,
                fac=fac,
                actor_user=current_user,
                verification_status="verified",
                ip_address=get_client_ip(request),
            )
    db.commit()
    return {"message": f"Updated {item.medicine_name}.", "item": _serialize_item(item)}


@router.delete("/{item_id}")
def delete_inventory_item(
    item_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_roles("dispensary")),
    db: Session = Depends(get_db),
):
    item = db.get(InventoryItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Inventory item not found.")
    if item.facility_id != current_user.facility_id:
        raise HTTPException(status_code=403, detail="Unauthorized to delete another dispensary's item.")

    med_label = f"{item.medicine_name} ({item.batch_lot_number})"
    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="INVENTORY_ITEM_DELETED",
        resource_type="inventory_item",
        resource_id=str(item.id),
        details={"label": med_label},
        ip_address=get_client_ip(request),
    )
    db.delete(item)
    db.commit()
    return {"message": f"Removed batch {med_label}."}
