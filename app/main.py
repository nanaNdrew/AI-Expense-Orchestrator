from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from contextlib import asynccontextmanager
import base64
from uuid import UUID

from app.database import engine, get_db, AsyncSessionLocal
from app.models import Base, Expense, LineItem, ProcessingStatus
from app.schemas import ExpenseResponse, ExpenseCreateResponse
from app.llm import extract_expense_from_image
from app.logger import setup_logging, logger

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Set up logging and db
    setup_logging()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Application startup complete")
    yield
    logger.info("Application shutdown")

app = FastAPI(title="Smart Expense Orchestrator", lifespan=lifespan)

async def process_expense_task(expense_id: UUID, image_data: bytes):
    try:
        # Convert image to base64
        base64_image = base64.b64encode(image_data).decode('utf-8')
        
        # Run extraction
        logger.info("Starting background task for extraction", expense_id=str(expense_id))
        extracted_data = extract_expense_from_image(base64_image)
        
        # Save to DB
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(Expense).where(Expense.id == expense_id))
            expense = result.scalar_one_or_none()
            
            if not expense:
                logger.error("Expense not found during background processing", expense_id=str(expense_id))
                return
            
            expense.status = ProcessingStatus.COMPLETED
            expense.merchant = extracted_data.merchant
            expense.date = extracted_data.date_of_transaction
            expense.total_amount = extracted_data.total_amount
            expense.currency = extracted_data.currency
            expense.category = extracted_data.category
            
            # Add line items
            for item in extracted_data.line_items:
                db_item = LineItem(
                    expense_id=expense.id,
                    description=item.description,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                    total_price=item.total_price
                )
                session.add(db_item)
            
            await session.commit()
            logger.info("Background task completed successfully", expense_id=str(expense_id))
            
    except Exception as e:
        logger.error("Background task failed", expense_id=str(expense_id), error=str(e))
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(Expense).where(Expense.id == expense_id))
            expense = result.scalar_one_or_none()
            if expense:
                expense.status = ProcessingStatus.FAILED
                expense.error_message = str(e)
                await session.commit()


@app.post("/expenses/", response_model=ExpenseCreateResponse)
async def upload_expense(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image files are allowed.")
    
    # Read file content
    image_data = await file.read()
    
    # Create initial expense record
    new_expense = Expense(status=ProcessingStatus.PROCESSING)
    db.add(new_expense)
    await db.commit()
    await db.refresh(new_expense)
    
    # Queue background task
    background_tasks.add_task(process_expense_task, new_expense.id, image_data)
    
    logger.info("Accepted expense upload", expense_id=str(new_expense.id))
    
    return ExpenseCreateResponse(
        id=new_expense.id,
        status=new_expense.status,
        message="Receipt uploaded successfully. Processing in background."
    )


@app.get("/expenses/{expense_id}", response_model=ExpenseResponse)
async def get_expense(expense_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Expense)
        .options(selectinload(Expense.line_items))
        .where(Expense.id == expense_id)
    )
    expense = result.scalar_one_or_none()
    
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")
        
    return expense

