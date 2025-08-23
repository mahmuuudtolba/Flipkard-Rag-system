from groq import Groq
from typing import List , Dict , Any , Optional
from dataclasses import dataclass
from src.config import get_settings

settings = get_settings()

@dataclass
class ChatMessage:
    role: str
    content: str


class RAGChainBuilder:
    
    def __init__(self , vector_store):
        self.vector_store = vector_store
        self.client = Groq(api_key=settings.GROQ_API_KEY )
        self.model = settings.RAG_MODEL
        self.history_store = {}


    def get_chat_history(self , session_id:str) -> List[ChatMessage]:
        """ Get chat history for a session"""
        if session_id not in self.history_store:
            self.history_store[session_id] = []
        return self.history_store[session_id]

    def rewrite_query_with_context(self , query:str , chat_history: List[ChatMessage]) -> str:
        """Rewrite user query to be standalone using chat history"""
        if not chat_history:
            return query
        
        system_prompt = """You are a query rewriter. Your ONLY task is to take the chat history + user's latest question and rewrite the user's question into a self-contained, standalone question.
Do NOT answer the question. Do NOT add extra details. Output ONLY the rewritten question."""
        
        # Build messages consistently (last 6 messages for context)
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add recent chat history as proper messages
        recent_history = chat_history[-6:]
        for msg in recent_history:
            messages.append({"role": msg.role, "content": msg.content})
        
        # Add current query
        messages.append({"role": "user", "content": f"Please rewrite this question to be standalone: {query}"})
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.1,
                max_tokens=200
            )
            rewritten_query = response.choices[0].message.content.strip()
            print(f"🔄 Original: {query}")
            print(f"🔄 Rewritten: {rewritten_query}")
            return rewritten_query
        except Exception as e:
            print(f"❌ Error rewriting query: {e}")
            return query  

    def retrieve_documents(self , query:str) -> List[str]:
        """Retrieve relevant documents"""
        try:
            retriever = self.vector_store.as_retriever(search_kwargs={"k": 3})
            docs = retriever.invoke(query)
            doc_texts = [doc.page_content for doc in docs]
            print(f"📄 Retrieved {len(doc_texts)} documents")
            return doc_texts
        except Exception as e:
            print(f"❌ Error retrieving documents: {e}")
            return []
        

    def generate_answer(self , query:str , context_docs: List[str] , chat_history: List[ChatMessage]) -> str:
        """Generate answer using retrieved context"""
        context = "\n\n".join([f"Document {i+1}: {doc}" for i, doc in enumerate(context_docs)])

        recent_history = chat_history[-4:]
        history_messages = []
        for msg in recent_history:
            history_messages.append(
                {
                    "role":msg.role , "content": msg.content
                }
            )


        system_prompt = f"""You're an e-commerce bot answering product-related queries using reviews and titles.
        Stick to context. Be concise and helpful.

        CONTEXT:
        {context}"""

        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(history_messages)
        messages.append({"role": "user", "content": query})

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.1,
                max_tokens=500
            )
            answer = response.choices[0].message.content.strip()
            print(f"✅ Generated answer: {answer[:100]}...")
            return answer
        except Exception as e:
            print(f"❌ Error generating answer: {e}")
            return "Sorry, I encountered an error while generating the response."
        

    def chat(self , query:str ,  session_id: str = "default") -> str:
        """Main chat method - simple and debuggable"""
        chat_history = self.get_chat_history(session_id)
        standalone_query = self.rewrite_query_with_context(query , chat_history)
        context_docs = self.retrieve_documents(standalone_query)
        answer = self.generate_answer(query , context_docs , chat_history)

        chat_history.append(ChatMessage(role="user", content=query))
        chat_history.append(ChatMessage(role="assistant", content=answer))

        if len(chat_history)>20:
            chat_history = chat_history[-20:]
            self.history_store[session_id] = chat_history


        return answer
    
    def clear_history(self, session_id: str = "default"):
        """Clear chat history for a session"""
        if session_id in self.history_store:
            del self.chat_histories[session_id]
            print(f"🧹 Cleared history for session: {session_id}")
    
    def get_history(self, session_id: str = "default") -> List[Dict[str, str]]:
        """Get chat history as list of dicts"""
        history = self.get_chat_history(session_id)
        return [{"role": msg.role, "content": msg.content} for msg in history]
