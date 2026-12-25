
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Ensure compatibility with ChromaDB embeddings
RUN pip install --no-cache-dir --force-reinstall --no-deps tokenizers==0.22.2

# Verify the required tokenizer API exists
RUN python -c "import tokenizers; from tokenizers import Tokenizer; assert hasattr(Tokenizer, 'enable_truncation'); print('Tokenizer version:', tokenizers.__version__)"

COPY . ./backend/

EXPOSE 8000

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
