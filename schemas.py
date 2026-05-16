from pydantic import BaseModel

class UserCreate(BaseModel):
    username: str
    password: str

class ProductCreate(BaseModel):
    name: str
    price: int

class Action(BaseModel):
    product_id: int
    quantity: int

class OutAction(BaseModel):
    product_id: int
    quantity: int
    target: str