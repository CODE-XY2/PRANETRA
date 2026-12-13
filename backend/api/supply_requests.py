"""Cross-Facility Supply & Shortage Coordination (/api/supply-requests) — Workflow C."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.core.audit import create_notification, record_audit_log
from backend.core.deps import get_client_ip, get_current_user, require_roles
from backend.core.security import generate_code
from backend.database import get_db
from backend.models import Facility, InventoryItem, StockMovement, SupplyRequest, User
from backend.schemas.platform import SupplyRequestCreate, SupplyRequestReview
from backend.services.medigrid import analyze_supply_gaps
from backend.services.seed_service import classify_expiry, classify_stock

router = APIRouter(prefix="/api/supply-requests", tags=["Supply Requests"])


def _serialize_supply_request(req: SupplyRequest) -> dict:
    return {
        "id": str(req.id),
        "request_code": req.request_code,
        "requesting_hospital_id": str(req.requesting_hospital_id),
        "requesting_hospital_name": req.requesting_hospital.name if req.requesting_hospital else "Hospital",
        "dispensary_id": str(req.dispensary_id) if req.dispensary_id else None,
        "dispensary_name": req.dispensary.name if req.dispensary else None,
        "medicine_name": req.medicine_name,
        "category": req.category,
        "requested_quantity": req.requested_quantity,
        "approved_quantity": req.approved_quantity,
        "shortage_severity": req.shortage_severity,
        "status": req.status,
        "hospital_notes": req.hospital_notes,
        "dispensary_notes": req.dispensary_notes,
        "medigrid_match_explanation": req.medigrid_match_explanation,
        "human_verification_checked": req.human_verification_checked,
        "verified_batch_lot": req.verified_batch_lot,
        "reviewed_at": req.reviewed_at.isoformat() if req.reviewed_at else None,
        "created_at": req.created_at.isoformat(),
    }


@router.get("")
def list_supply_requests(
    current_user: User = Depends(require_roles("hospital", "dispensary")),
    db: Session = Depends(get_db),
):
    stmt = select(SupplyRequest).options(
        joinedload(SupplyRequest.requesting_hospital),
        joinedload(SupplyRequest.dispensary),
    )
    if current_user.role == "hospital" and current_user.facility_id:
        stmt = stmt.where(SupplyRequest.requesting_hospital_id == current_user.facility_id)
    elif current_user.role == "dispensary" and current_user.facility_id:
        stmt = stmt.where(
            (SupplyRequest.dispensary_id == current_user.facility_id)
            | (SupplyRequest.dispensary_id.is_(None))
        )

    rows = db.scalars(stmt.order_by(SupplyRequest.created_at.desc())).all()
    return {"supply_requests": [_serialize_supply_request(r) for r in rows]}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_supply_request(
    payload: SupplyRequestCreate,
    request: Request,
    current_user: User = Depends(require_roles("hospital")),
    db: Session = Depends(get_db),
):
    if not current_user.facility_id:
        raise HTTPException(status_code=403, detail="Hospital operator has no facility.")

    # Run MediGrid Supply Gap matching automatically (strictly excluding expired stock)
    gap_analysis = analyze_supply_gaps(
        db,
        medicine_query=payload.medicine_name.strip(),
        hospital_id=current_user.facility_id,
    )
    recs = gap_analysis["recommendations"]
    top_rec = recs[0] if recs else None
    candidates = top_rec["candidate_matches"] if top_rec else []

    chosen_disp_id = payload.dispensary_id
    if chosen_disp_id is None and candidates:
        chosen_disp_id = uuid.UUID(candidates[0]["dispensary_id"])

    if chosen_disp_id:
        disp_fac = db.get(Facility, chosen_disp_id)
        if not disp_fac or disp_fac.facility_type != "dispensary":
            raise HTTPException(status_code=404, detail="Selected dispensary not found.")

    code = generate_code("SUP", 5)
    while db.scalar(select(SupplyRequest).where(SupplyRequest.request_code == code)):
        code = generate_code("SUP", 5)

    match_explanation = {
        "matched_dispensary": candidates[0]["dispensary_name"] if candidates else "Pending manual assignment",
        "available_valid_qty": candidates[0]["available_quantity"] if candidates else 0,
        "excluded_expired_batches": top_rec["records_analysed"]["expired_batches_excluded"] if top_rec else 0,
        "distance_km": candidates[0]["distance_km"] if candidates else None,
        "requires_human_verification": True,
        "candidate_count": len(candidates),
    }

    sup = SupplyRequest(
        request_code=code,
        requesting_hospital_id=current_user.facility_id,
        dispensary_id=chosen_disp_id,
        medicine_name=payload.medicine_name.strip(),
        category=payload.category.strip(),
        requested_quantity=payload.requested_quantity,
        shortage_severity=payload.shortage_severity,
        status="requested" if chosen_disp_id else "shortage_reported",
        hospital_notes=payload.hospital_notes,
        medigrid_match_explanation=match_explanation,
        requested_by_user_id=current_user.id,
    )
    db.add(sup)
    db.flush()

    if chosen_disp_id:
        create_notification(
            db,
            facility_id=chosen_disp_id,
            target_role="dispensary",
            title=f"Supply Request {code}: {payload.medicine_name}",
            message=f"Hospital requested {payload.requested_quantity} units ({payload.shortage_severity}). Human batch check required.",
            category="supply_request",
            related_entity_type="supply_request",
            related_entity_id=sup.id,
        )

    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="SUPPLY_REQUEST_CREATED",
        resource_type="supply_request",
        resource_id=code,
        details={"medicine": payload.medicine_name, "qty": payload.requested_quantity},
        ip_address=get_client_ip(request),
    )
    db.commit()

    hydrated = db.scalar(
        select(SupplyRequest)
        .where(SupplyRequest.id == sup.id)
        .options(joinedload(SupplyRequest.requesting_hospital), joinedload(SupplyRequest.dispensary))
    )
    return {
        "message": f"Supply coordination request {code} submitted.",
        "supply_request": _serialize_supply_request(hydrated),
        "medigrid_analysis": top_rec,
    }


@router.patch("/{request_id}/review")
def review_supply_request(
    request_id: uuid.UUID,
    payload: SupplyRequestReview,
    request: Request,
    current_user: User = Depends(require_roles("dispensary")),
    db: Session = Depends(get_db),
):
    """Dispensary review & atomic transfer fulfillment requiring explicit human batch verification."""
    sup = db.scalar(
        select(SupplyRequest)
        .where(SupplyRequest.id == request_id)
        .options(joinedload(SupplyRequest.requesting_hospital), joinedload(SupplyRequest.dispensary))
    )
    if not sup:
        raise HTTPException(status_code=404, detail="Supply request not found.")
    if sup.dispensary_id and sup.dispensary_id != current_user.facility_id:
        raise HTTPException(status_code=403, detail="This request belongs to another dispensary.")
    if sup.status in ("fulfilled", "rejected"):
        raise HTTPException(status_code=400, detail=f"Request {sup.request_code} is already {sup.status}.")

    now = datetime.now(timezone.utc)
    today = date.today()
    sup.dispensary_id = current_user.facility_id

    if payload.status in ("approved", "fulfilled"):
        if not payload.human_verification_checked:
            raise HTTPException(
                status_code=400,
                detail="Human pharmacist verification checkbox is required before approving or fulfilling any supply transfer.",
            )
        qty_to_approve = payload.approved_quantity if payload.approved_quantity is not None else sup.requested_quantity
        if qty_to_approve <= 0:
            raise HTTPException(status_code=400, detail="Approved quantity must be greater than 0.")

        # Locate matching non-expired batch in dispensary inventory
        item_stmt = select(InventoryItem).where(
            InventoryItem.facility_id == current_user.facility_id,
            InventoryItem.expiry_date >= today,
            InventoryItem.quantity >= qty_to_approve,
        )
        if payload.verified_batch_lot:
            item_stmt = item_stmt.where(InventoryItem.batch_lot_number == payload.verified_batch_lot.strip())
        else:
            item_stmt = item_stmt.where(InventoryItem.medicine_name.ilike(f"%{sup.medicine_name}%"))

        batch_item = db.scalar(item_stmt.order_by(InventoryItem.expiry_date.asc()))
        if not batch_item:
            raise HTTPException(
                status_code=400,
                detail=(
                    "No valid non-expired batch with sufficient quantity found at your dispensary. "
                    "Expired batches cannot be approved for transfer."
                ),
            )

        # Verify selected lot is not expired even if explicitly named
        if batch_item.expiry_date < today or classify_expiry(batch_item.expiry_date, today) == "expired":
            raise HTTPException(
                status_code=400,
                detail=f"Batch {batch_item.batch_lot_number} is expired and blocked from transfer.",
            )

        sup.approved_quantity = qty_to_approve
        sup.human_verification_checked = True
        sup.verified_batch_lot = batch_item.batch_lot_number

        # Update inventory atomically on fulfillment or confirmed approval
        batch_item.quantity -= qty_to_approve
        batch_item.stock_status = classify_stock(batch_item.quantity, batch_item.reorder_threshold)
        batch_item.last_updated_at = now
        batch_item.updated_by_user_id = current_user.id

        db.add(
            StockMovement(
                inventory_item_id=batch_item.id,
                facility_id=current_user.facility_id,
                movement_type="transfer_out",
                quantity_delta=-qty_to_approve,
                quantity_after=batch_item.quantity,
                reference_type="supply_request",
                reference_id=sup.id,
                notes=f"Verified transfer to {sup.requesting_hospital.name if sup.requesting_hospital else 'Hospital'} ({sup.request_code})",
                performed_by_user_id=current_user.id,
            )
        )

    sup.status = payload.status
    sup.dispensary_notes = payload.dispensary_notes
    sup.reviewed_by_user_id = current_user.id
    sup.reviewed_at = now

    create_notification(
        db,
        facility_id=sup.requesting_hospital_id,
        target_role="hospital",
        title=f"Supply Request {sup.request_code}: {payload.status.replace('_', ' ').title()}",
        message=(
            f"Dispensary updated {sup.medicine_name} request to {payload.status}"
            + (f" (Lot {sup.verified_batch_lot}, Qty {sup.approved_quantity})." if sup.verified_batch_lot else ".")
        ),
        category="supply_request",
        related_entity_type="supply_request",
        related_entity_id=sup.id,
    )

    record_audit_log(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="SUPPLY_REQUEST_REVIEWED",
        resource_type="supply_request",
        resource_id=sup.request_code,
        details={
            "status": payload.status,
            "approved_quantity": sup.approved_quantity,
            "verified_batch_lot": sup.verified_batch_lot,
            "human_verified": sup.human_verification_checked,
        },
        ip_address=get_client_ip(request),
    )
    db.commit()

    hydrated = db.scalar(
        select(SupplyRequest)
        .where(SupplyRequest.id == sup.id)
        .options(joinedload(SupplyRequest.requesting_hospital), joinedload(SupplyRequest.dispensary))
    )
    return {
        "message": f"Supply request {sup.request_code} updated to {payload.status}.",
        "supply_request": _serialize_supply_request(hydrated),
    }
