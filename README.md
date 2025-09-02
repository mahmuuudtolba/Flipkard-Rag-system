### RAG-product recommender

A simple chatbot that answers product questions using Flipkart reviews. It combines a search over product reviews with an AI model to give grounded, concise answers.

### Tools Used
- **FastAPI**: serves a lightweight chat UI and backend.
- **LangChain**: wires up retrieval + generation.
- **Groq**: large language model for answers.
- **Hugging Face**: embeddings to index reviews.
- **PostgreSQL with pgvector**: stores chat history and vector embeddings.
- **Prometheus**: basic metrics at `/api/v1/metrics`.
- **Docker/Kubernetes**: optional deployment.

### How It Works
1. Product reviews are turned into vectors (numbers) using embeddings and stored in PostgreSQL.
2. Chat history is also stored in PostgreSQL.


3. When you ask a question, the app finds the most relevant reviews from PostgreSQL.
4. The AI model reads those reviews and your chat history to generate a concise answer.

### Quick Start
1.  **Enable pgvector extension:** Before running the application, you need to enable the `vector` extension in your PostgreSQL database. You can do this by connecting to your database and running:
    ```sql
    CREATE EXTENSION IF NOT EXISTS vector;
    ```
2.  **Configure environment variables:** Add a `.env` file with your keys (Groq, Hugging Face, and PostgreSQL).
3.  **Install and run:**
    ```
    pip install -r requirements.txt
    uvicorn app:app --reload
    ```
4.  **Interact with the API:** Open `http://localhost:8000/docs` to see the API documentation and chat. Metrics are available at `/api/v1/metrics`.

### Layout
- `app.py`: web app and routes
- `src/`: data loading, RAG chain, configuration and routes
- `data/flipkart_product_review.csv`: sample data
