from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from datetime import date, datetime
from uuid import UUID
from app.models import ProcessingStatus

# LLM Extraction Schemas
class LineItemExtraction(BaseModel):
    description: str = Field(description="Description of the purchased item")
    quantity: float = Field(default=1.0, description="Quantity of the item")
    unit_price: Optional[float] = Field(default=None, description="Price per single unit")
    total_price: float = Field(description="Total price for this line item (quantity * unit_price)")

class ExpenseExtraction(BaseModel):
    merchant: str = Field(description="Name of the merchant or store")
    date_of_transaction: date = Field(description="Date of the transaction in YYYY-MM-DD format", alias="date")
    total_amount: float = Field(description="Total amount paid, including tax")
    currency: str = Field(description="3-letter currency code (e.g., USD, EUR)", max_length=3)
    category: str = Field(description="Expense category (e.g., Food, Transport, Office Supplies)")
    line_items: List[LineItemExtraction] = Field(description="List of individual items purchased")

# API Response Schemas
class LineItemResponse(BaseModel):
    id: UUID
    description: str
    quantity: Optional[float]
    unit_price: Optional[float]
    total_price: float
    
    model_config = ConfigDict(from_attributes=True)

class ExpenseResponse(BaseModel):
    id: UUID
    status: ProcessingStatus
    error_message: Optional[str] = None
    merchant: Optional[str] = None
    date: Optional[date] = None
    total_amount: Optional[float] = None
    currency: Optional[str] = None
    category: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    line_items: List[LineItemResponse] = []
    
    model_config = ConfigDict(from_attributes=True)

class ExpenseCreateResponse(BaseModel):
    id: UUID
    status: ProcessingStatus
    message: str
