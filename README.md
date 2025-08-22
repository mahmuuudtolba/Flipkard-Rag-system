### Flipkart RAG Product Recommender

A simple chatbot that answers product questions using Flipkart reviews. It combines a search over product reviews with an AI model to give grounded, concise answers.

### Tools Used
- **Flask**: serves a lightweight chat UI and backend.
- **LangChain**: wires up retrieval + generation.
- **Groq**: large language model for answers.
- **Hugging Face**: embeddings to index reviews.
- **Astra DB**: vector database to store and search reviews.
- **Prometheus**: basic metrics at `/metrics`.
- **Docker/Kubernetes**: optional deployment.

### How It Works 
1. Product reviews are turned into vectors (numbers) using embeddings.
2. When you ask a question, the app finds the most relevant reviews.
3. The AI model reads those reviews and answers briefly.

### Quick Start
1. Add a `.env` with your keys (Groq, Hugging Face, Astra DB).
2. Install and run:
```
pip install -r requirements.txt
python app.py
```
3. Open `http://localhost:5000` to chat. Metrics at `/metrics`.

### Layout
- `app.py`: web app and routes
- `flipkart/`: data loading, RAG chain, configuration
- `templates/index.html`: chat page
- `data/flipkart_product_review.csv`: sample data

Note: The `src/` folder is unused placeholders; the app uses `flipkart/`.
