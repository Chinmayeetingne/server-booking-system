from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app import models, schemas
from datetime import datetime,timezone, time, timedelta
from sqlalchemy import asc

router = APIRouter(prefix="/servers", tags=["servers"])

@router.get("/", response_model=list[schemas.ServerOut])
def list_servers(db: Session = Depends(get_db)):
    return db.query(models.Server).all()

@router.post("/", response_model=schemas.ServerOut)
def create_server(server: schemas.ServerCreate, db: Session = Depends(get_db)):
    existing = db.query(models.Server).filter(models.Server.name == server.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Server already exists")
    new = models.Server(name=server.name, description=server.description)
    db.add(new)
    db.commit()
    db.refresh(new)
    return new

# Endpoint to return servers with computed status (backend-driven)
@router.get("/status")
def list_servers_with_status(db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    servers = db.query(models.Server).all()
    out = []

    for s in servers:
        # Active booking
        active = (
            db.query(models.Booking)
            .join(models.User, models.User.id == models.Booking.user_id)
            .filter(
                models.Booking.server_id == s.id,
                models.Booking.start_time <= now,
                models.Booking.end_time > now
            )
            .with_entities(
                models.Booking.id,
                models.Booking.user_id,
                models.User.name.label("user_name"),
                models.Booking.start_time,
                models.Booking.end_time
            )
            .first()
        )

        # Next booking
        future = (
            db.query(models.Booking)
            .filter(
                models.Booking.server_id == s.id,
                models.Booking.start_time > now
            )
            .order_by(asc(models.Booking.start_time))
            .first()
        )

        # Default values
        current_status = "available"
        current_booking = None
        current_user = None
        next_slot = None

        # If server is currently active
        if active:
            current_status = "in_use"
            # active booking details
            current_booking = {
                "id": active.id,
                "user_id": active.user_id,
                "user_name": active.user_name, 
                "start_time": active.start_time.isoformat(),
                "end_time": active.end_time.isoformat()
            }

            # Get user info
            user = (
                db.query(models.User)
                .filter(models.User.id == active.user_id)
                .first()
            )

            if user:
                current_user = {
                    "id": user.id,
                    "name": user.name,
                    "email": user.email
                }

            # Next slot (after this one)
            if future:
                next_slot = future.end_time.isoformat()

        # If server has a future booking
        elif future:
            current_status = "reserved"
            next_slot = future.end_time.isoformat()

        # DB enum status
        stored_status = s.status.value if hasattr(s.status, "value") else None

        out.append({
            "id": s.id,
            "name": s.name,
            "description": s.description,
            "stored_status": stored_status,
            "current_status": current_status,
            "in_use": current_status == "in_use",
            "current_booking": current_booking,
            "current_user": current_user,        # 🔥 <-- ADDED HERE
            "next_slot": next_slot
        })

    return out
