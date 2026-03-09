import time
import base64
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
from app.config import settings
from app.schemas import ExpenseExtraction
from app.logger import logger

def extract_expense_from_image(base64_image: str) -> ExpenseExtraction:
    start_time = time.time()
    
    # Initialize the model
    llm = ChatOpenAI(
        model="gpt-4o",
        temperature=0.0,
        api_key=settings.openai_api_key,
        max_tokens=2048
    )
    
    # Use LangChain's structured output capability
    structured_llm = llm.with_structured_output(ExpenseExtraction, include_raw=True)
    
    # Prepare the message with the image
    message = HumanMessage(
        content=[
            {"type": "text", "text": "Extract the expense details, including all line items, from this receipt image. "
                                     "Ensure you output valid data adhering strictly to the schema."},
            {
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"},
            },
        ]
    )
    
    logger.info("Starting LLM extraction")
    
    try:
        raw_result = structured_llm.invoke([message])
        latency = time.time() - start_time
        
        parsed = raw_result["parsed"]
        raw_response = raw_result.get("raw")
        
        token_usage = {}
        if raw_response and hasattr(raw_response, 'response_metadata'):
            token_usage = raw_response.response_metadata.get('token_usage', {})

        logger.info(
            "LLM extraction successful",
            latency_seconds=round(latency, 2),
            merchant=parsed.merchant,
            prompt_tokens=token_usage.get('prompt_tokens', 0),
            completion_tokens=token_usage.get('completion_tokens', 0),
            total_tokens=token_usage.get('total_tokens', 0)
        )
        return parsed
    except Exception as e:
        latency = time.time() - start_time
        logger.error(
            "LLM extraction failed",
            error=str(e),
            latency_seconds=round(latency, 2)
        )
        raise
