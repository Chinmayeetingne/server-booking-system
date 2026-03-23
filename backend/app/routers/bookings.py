from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app import models, schemas
from datetime import datetime, timezone, timedelta
from app.websocket_manager import manager

router = APIRouter(prefix="/bookings", tags=["bookings"])

MIN_ADVANCE_MINUTES = 5
MAX_DURATION_HOURS = 4

@router.post("/", response_model=schemas.BookingOut)
def create_booking(booking: schemas.BookingCreate, db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    start = booking.start_time
    end = booking.end_time

    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    if end.tzinfo is None:
        end = end.replace(tzinfo=timezone.utc)

    if start < now + timedelta(minutes=MIN_ADVANCE_MINUTES):
        raise HTTPException(status_code=400, detail="Booking must be made in advance")

    if end <= start:
        raise HTTPException(status_code=400, detail="End must be after start")

    if (end - start) > timedelta(hours=MAX_DURATION_HOURS):
        raise HTTPException(status_code=400, detail=f"Max booking duration is {MAX_DURATION_HOURS} hours")

    # conflict check
    conflict = db.query(models.Booking).filter(
        models.Booking.server_id==booking.server_id,
        models.Booking.end_time > start,
        models.Booking.start_time < end
    ).first()
    if conflict:
        raise HTTPException(status_code=400, detail="Server already booked for this time")

    new = models.Booking(user_id=booking.user_id, server_id=booking.server_id, start_time=start, end_time=end)
    db.add(new)
    db.commit()
    db.refresh(new)

    # broadcast
    import asyncio
    try:
        asyncio.get_event_loop().create_task(manager.broadcast({"type":"booking_created","booking_id": new.id}))
        asyncio.get_event_loop().create_task(manager.broadcast({"type":"refresh_servers"}))
    except RuntimeError:
        pass

    return new

@router.get("/", response_model=list[schemas.BookingOut])
def list_bookings(db: Session = Depends(get_db)):
    return db.query(models.Booking).order_by(models.Booking.start_time.desc()).all()

@router.get("/user/{user_id}", response_model=list[schemas.BookingOut])
def bookings_by_user(user_id: int, db: Session = Depends(get_db)):
    return db.query(models.Booking).filter(models.Booking.user_id==user_id).order_by(models.Booking.start_time.desc()).all()

@router.delete("/{booking_id}")
def cancel_booking(booking_id: int, db: Session = Depends(get_db)):
    b = db.query(models.Booking).filter(models.Booking.id==booking_id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Booking not found")
    db.delete(b)
    db.commit()
    import asyncio
    try:
        asyncio.get_event_loop().create_task(manager.broadcast({"type":"booking_cancelled","booking_id":booking_id}))
        asyncio.get_event_loop().create_task(manager.broadcast({"type":"refresh_servers"}))
    except RuntimeError:
        pass
    return {"detail":"deleted"}
