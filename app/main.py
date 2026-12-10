from decimal import Decimal

from fastapi import Depends, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import select, text, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.fees import calculate_fee
from app.models import Customer, Recipient, Transfer

MIN_AMOUNT = Decimal("10")
MAX_AMOUNT = Decimal("1000")
VALID_STATUSES = {"PENDING", "PAID", "FAILED", "CANCELLED"}

app = FastAPI(title="Wiremit Transfers Service")


class CreateTransfer(BaseModel):
    customerId: int
    recipientId: int
    amount: Decimal


def error(status_code: int, message):
    return JSONResponse(status_code=status_code, content={"detail": message})


def serialize(t: Transfer) -> dict:
    # Money is returned as strings like "103.00" so no precision is lost
    return {
        "id": t.id,
        "customerId": t.customer_id,
        "recipientId": t.recipient_id,
        "amount": f"{t.amount:.2f}",
        "fee": f"{t.fee:.2f}",
        "total": f"{t.total:.2f}",
        "status": t.status,
        "createdAt": t.created_at.isoformat(),
    }


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request, exc):
    # FastAPI returns 422 by default. The brief asks for 400 with a clear message.
    messages = []
    for err in exc.errors():
        field = ".".join(str(p) for p in err["loc"] if p != "body")
        messages.append(f"{field}: {err['msg']}")
    return error(400, messages)


@app.get("/health")
def health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return error(503, "Database unreachable")
    return {"status": "ok"}


@app.post("/transfers", status_code=201)
def create_transfer(body: CreateTransfer, db: Session = Depends(get_db)):
    amount = body.amount
    if not amount.is_finite():
        return error(400, "amount must be a valid number")
    if amount < MIN_AMOUNT or amount > MAX_AMOUNT:
        return error(400, "amount must be between 10 and 1000")
    if amount.as_tuple().exponent < -2:
        return error(400, "amount cannot have more than 2 decimal places")

    customer = db.get(Customer, body.customerId)
    if customer is None:
        return error(400, f"customer {body.customerId} does not exist")

    recipient = db.get(Recipient, body.recipientId)
    if recipient is None or recipient.customer_id != customer.id:
        return error(
            400,
            f"recipient {body.recipientId} does not exist or does not belong to customer {customer.id}",
        )

    fee = calculate_fee(amount)
    transfer = Transfer(
        customer_id=customer.id,
        recipient_id=recipient.id,
        amount=amount,
        fee=fee,
        total=amount + fee,
        status="PENDING",
    )
    db.add(transfer)
    db.commit()
    db.refresh(transfer)
    return JSONResponse(status_code=201, content=serialize(transfer))


@app.get("/transfers/{transfer_id}")
def get_transfer(transfer_id: int, db: Session = Depends(get_db)):
    transfer = db.get(Transfer, transfer_id)
    if transfer is None:
        return error(404, "Transfer not found")
    return serialize(transfer)


@app.patch("/transfers/{transfer_id}/cancel")
def cancel_transfer(transfer_id: int, db: Session = Depends(get_db)):
    # One atomic UPDATE: it only changes the row if it is still PENDING,
    # so two simultaneous cancel requests cannot both succeed.
    result = db.execute(
        update(Transfer)
        .where(Transfer.id == transfer_id, Transfer.status == "PENDING")
        .values(status="CANCELLED")
    )
    db.commit()

    transfer = db.get(Transfer, transfer_id)
    if transfer is None:
        return error(404, "Transfer not found")
    if result.rowcount == 0:
        return error(409, f"Only PENDING transfers can be cancelled (this one is {transfer.status})")
    db.refresh(transfer)
    return serialize(transfer)


@app.get("/customers/{customer_id}/transfers")
def list_customer_transfers(
    customer_id: int, status: str | None = None, db: Session = Depends(get_db)
):
    if db.get(Customer, customer_id) is None:
        return error(404, "Customer not found")

    query = select(Transfer).where(Transfer.customer_id == customer_id)
    if status is not None:
        status = status.upper()
        if status not in VALID_STATUSES:
            return error(400, f"status must be one of {sorted(VALID_STATUSES)}")
        query = query.where(Transfer.status == status)

    query = query.order_by(Transfer.created_at.desc(), Transfer.id.desc())
    return [serialize(t) for t in db.scalars(query)]