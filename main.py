from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from database import SessionLocal, engine
import models
from models import User, Product, Incoming, Outgoing
from schemas import *

from auth import (
    hash_password,
    verify_password,
    create_token
)

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

# ---------------- CORS ----------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# ---------------- DATABASE ----------------

def db():
    d = SessionLocal()
    try:
        yield d
    finally:
        d.close()

# ---------------- AUTH ----------------

@app.post("/register")
def register(data: UserCreate, db: Session = Depends(db)):

    check = db.query(User).filter(
        User.username == data.username
    ).first()

    if check:
        return {"error": "user already exists"}

    user = User(
        username=data.username,
        password=hash_password(data.password)
    )

    db.add(user)
    db.commit()

    return {"message": "created"}

@app.post("/login")
def login(data: UserCreate, db: Session = Depends(db)):

    user = db.query(User).filter(
        User.username == data.username
    ).first()

    if not user:
        return {"error": "wrong username"}

    if not verify_password(data.password, user.password):
        return {"error": "wrong password"}

    token = create_token({
        "user": user.username
    })

    return {
        "access_token": token
    }

# ---------------- PRODUCTS ----------------

@app.post("/products")
def create_product(
    data: ProductCreate,
    db: Session = Depends(db)
):

    p = Product(
        name=data.name,
        price=data.price,
        quantity=0
    )

    db.add(p)
    db.commit()

    return {"message": "created"}

@app.get("/products")
def get_products(db: Session = Depends(db)):

    products = db.query(Product).all()

    return products

# ---------------- STOCK ----------------

@app.get("/stock")
def stock(db: Session = Depends(db)):

    return db.query(Product).all()

# ---------------- INCOMING ----------------

@app.post("/incoming")
def incoming(
    data: Action,
    db: Session = Depends(db)
):

    p = db.query(Product).filter(
        Product.id == data.product_id
    ).first()

    if not p:
        return {"error": "product not found"}

    p.quantity += data.quantity

    i = Incoming(
        product_id=data.product_id,
        quantity=data.quantity
    )

    db.add(i)
    db.commit()

    return {"message": "incoming added"}

@app.get("/incoming")
def get_incoming(db: Session = Depends(db)):

    data = db.query(Incoming).all()

    result = []

    for i in data:

        p = db.query(Product).filter(
            Product.id == i.product_id
        ).first()

        result.append({
            "id": i.id,
            "product": p.name if p else "Unknown",
            "quantity": i.quantity,
            "created_at": str(i.created_at)
        })

    return result

# ---------------- OUTGOING ----------------

@app.post("/outgoing")
def outgoing(
    data: OutAction,
    db: Session = Depends(db)
):

    p = db.query(Product).filter(
        Product.id == data.product_id
    ).first()

    if not p:
        return {"error": "product not found"}

    if p.quantity < data.quantity:
        return {"error": "not enough stock"}

    p.quantity -= data.quantity

    o = Outgoing(
        product_id=data.product_id,
        quantity=data.quantity,
        target=data.target
    )

    db.add(o)
    db.commit()

    return {"message": "outgoing added"}

@app.get("/outgoing")
def get_outgoing(db: Session = Depends(db)):

    data = db.query(Outgoing).all()

    result = []

    for o in data:

        p = db.query(Product).filter(
            Product.id == o.product_id
        ).first()

        result.append({
            "id": o.id,
            "product": p.name if p else "Unknown",
            "quantity": o.quantity,
            "target": o.target,
            "created_at": str(o.created_at)
        })

    return result

# ---------------- STATS ----------------

@app.get("/stats")
def stats(db: Session = Depends(db)):

    products = db.query(Product).all()

    total_stock = sum(
        [p.quantity for p in products]
    )

    return {
        "total_products": db.query(Product).count(),
        "total_incoming": db.query(Incoming).count(),
        "total_outgoing": db.query(Outgoing).count(),
        "total_stock": total_stock
    }

# ---------------- REPORT ----------------

@app.get("/report")
def report(db: Session = Depends(db)):

    incoming = db.query(Incoming).all()
    outgoing = db.query(Outgoing).all()

    return {
        "incoming_count": len(incoming),
        "outgoing_count": len(outgoing),
        "incoming": incoming,
        "outgoing": outgoing
    }

# ---------------- CHART ----------------

@app.get("/chart")
def chart(db: Session = Depends(db)):

    incoming = db.query(Incoming).all()
    outgoing = db.query(Outgoing).all()

    labels = []
    incoming_data = []
    outgoing_data = []

    for i in incoming:
        labels.append(f"In-{i.id}")
        incoming_data.append(i.quantity)

    for o in outgoing:
        outgoing_data.append(o.quantity)

    while len(outgoing_data) < len(labels):
        outgoing_data.append(0)

    return {
        "labels": labels,
        "incoming": incoming_data,
        "outgoing": outgoing_data
    }