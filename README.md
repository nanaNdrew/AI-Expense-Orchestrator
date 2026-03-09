# Smart Expense Orchestrator

This project is a high-performance backend service built with FastAPI and PostgreSQL, designed to asynchronously process receipt uploads and extract structured data using LLMs (OpenAI's GPT-4o).

## Features

- **Asynchronous Processing**: Upload endpoints return quickly, while LLM extraction happens in the background.
- **Relational Data Storage**: Normalized PostgreSQL schema with support for expenses and their line-item breakdowns.
- **Multi-currency**: Amounts and their corresponding currencies are properly handled.
- **Strict Validation**: Pydantic models validate all incoming API requests and LLM outputs.
- **Structured Logging**: Track LLM latency, token usage, and system events.

## Setup

1. Copy `.env` and set your `OPENAI_API_KEY`.
2. Run `docker-compose up --build`.
3. The API will be available at `http://localhost:8000`.

