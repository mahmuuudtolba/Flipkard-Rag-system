from groq import Groq
from typing import List , Dict 
from dataclasses import dataclass
from src.config import get_settings
import asyncio
from src.database import get_db_connection
from src.utils.logger import get_logger
from src.utils.custom_exception import CustomException

settings = get_settings()
logger = get_logger(__name__)

@dataclass
class ChatMessage:
    role: str
    content: str


class RAGChainBuilder:
    
    def __init__(self , vector_store):
        self.vector_store = vector_store
        self.client = Groq(api_key=settings.GROQ_API_KEY )
        self.model = settings.RAG_MODEL



    async def get_chat_history(self, session_id: str, user_id: int) -> List[ChatMessage]:
        """ Get chat history for a session and user"""
        async with get_db_connection() as conn:
            try:
                logger.info(f"Getting chat history for session: {session_id} and user: {user_id}")
                async with conn.cursor() as cur:
                    await cur.execute(
                        "SELECT role, content FROM chat_history WHERE session_id = %s AND user_id = %s ORDER BY created_at ASC",
                        (session_id, user_id)
                    )
                    rows = await cur.fetchall()
                    history = [ChatMessage(role=row[0], content=row[1]) for row in rows]
                    return history
            except Exception as e:
                logger.error(f"Error getting chat history for session: {session_id}")
                raise CustomException(f"Failed to get chat history for session: {session_id}", e)


    async def rewrite_query_with_context(self , query:str , chat_history: List[ChatMessage]) -> str:
        """Rewrite user query to be standalone using chat history"""
        if not chat_history:
            return query
        def _call_llm():
            system_prompt = """You are a query rewriter. Your ONLY task is to take the chat history + user's latest question and rewrite the user's question into a self-contained, standalone question.
    Do NOT answer the question. Do NOT add extra details. Output ONLY the rewritten question."""
            
            messages = [{"role": "system", "content": system_prompt}]
            
            recent_history = chat_history[-6:]
            for msg in recent_history:
                messages.append({"role": msg.role, "content": msg.content})
            
            messages.append({"role": "user", "content": f"Please rewrite this question to be standalone: {query}"})
            
            try:
                logger.info("Rewriting query with context")
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=0.1,
                    max_tokens=200
                )
                rewritten_query = response.choices[0].message.content.strip()
                logger.info(f"Original query: {query}")
                logger.info(f"Rewritten query: {rewritten_query}")
                return rewritten_query
            except Exception as e:
                logger.error("Error rewriting query")
                raise CustomException("Failed to rewrite query", e)
            
        response = await asyncio.to_thread(_call_llm)
        return response

    async def retrieve_documents(self, query: str) -> List[str]:
        """Retrieve relevant documents asynchronously"""
        def _retrieve():
            try:
                logger.info(f"Retrieving documents for query: {query}")
                retriever = self.vector_store.as_retriever(search_kwargs={"k": 3})
                docs = retriever.invoke(query)  # blocking call
                doc_texts = [doc.page_content for doc in docs]
                logger.info(f"Retrieved {len(doc_texts)} documents")
                return doc_texts
            except Exception as e:
                logger.error(f"Error retrieving documents for query: {query}")
                raise CustomException(f"Failed to retrieve documents for query: {query}", e)

        return await asyncio.to_thread(_retrieve)


    async def generate_answer(self, query: str, context_docs: List[str], chat_history: List[ChatMessage]) -> str:
        """Generate answer using retrieved context asynchronously"""

        def _generate():
            context = "\n\n".join([f"Document {i+1}: {doc}" for i, doc in enumerate(context_docs)])

            recent_history = chat_history[-4:]
            history_messages = [{"role": msg.role, "content": msg.content} for msg in recent_history]

            system_prompt = f"""You're an e-commerce bot answering product-related queries using reviews and titles.
            Stick to context. Be concise and helpful.

            CONTEXT:
            {context}"""

            messages = [{"role": "system", "content": system_prompt}]
            messages.extend(history_messages)
            messages.append({"role": "user", "content": query})

            try:
                logger.info("Generating answer")
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=0.1,
                    max_tokens=500
                )
                answer = response.choices[0].message.content.strip()
                logger.info(f"Generated answer: {answer[:100]}...")
                return answer
            except Exception as e:
                logger.error("Error generating answer")
                raise CustomException("Failed to generate answer", e)

        return await asyncio.to_thread(_generate)

    async def chat(self, query: str, session_id: str = "default", user_id: int = None) -> str:
        """Main chat method - simple and debuggable"""
        if user_id is None:
            raise CustomException("User ID is required for chat")
            
        chat_history = await self.get_chat_history(session_id, user_id)
        standalone_query = await self.rewrite_query_with_context(query, chat_history)
        context_docs = await self.retrieve_documents(standalone_query)
        answer = await self.generate_answer(query, context_docs, chat_history)

        async with get_db_connection() as conn:
            try:
                logger.info(f"Saving chat history for session: {session_id}")
                async with conn.cursor() as cur:
                    await cur.execute(
                        "INSERT INTO chat_history (user_id, session_id, role, content) VALUES (%s, %s, %s, %s)",
                        (user_id, session_id, "user", query)
                    )
                    await cur.execute(
                        "INSERT INTO chat_history (user_id, session_id, role, content) VALUES (%s, %s, %s, %s)",
                        (user_id, session_id, "assistant", answer)
                    )
                    await conn.commit()
                    # Truncate history
                    await cur.execute("SELECT COUNT(*) FROM chat_history WHERE session_id = %s", (session_id,))
                    count = (await cur.fetchone())[0]
                    if count > 5:
                        logger.info(f"Truncating chat history for session: {session_id}")
                        await cur.execute('''
                            DELETE FROM chat_history
                            WHERE id IN (
                                SELECT id FROM chat_history
                                WHERE session_id = %s AND user_id = %s
                                ORDER BY created_at ASC
                                LIMIT %s
                            )
                        ''', (session_id, user_id, count - 5))
                        await conn.commit()
            except Exception as e:
                logger.error(f"Error saving chat history for session: {session_id}")
                raise CustomException(f"Failed to save chat history for session: {session_id}", e)

        return answer
    
    async def clear_history(self, session_id: str = "default", user_id: int = None):
        """Clear chat history for a session and user"""
        if user_id is None:
            raise CustomException("User ID is required to clear history")
            
        async with get_db_connection() as conn:
            try:
                logger.info(f"Clearing chat history for session: {session_id} and user: {user_id}")
                async with conn.cursor() as cur:
                    await cur.execute(
                        "DELETE FROM chat_history WHERE session_id = %s AND user_id = %s",
                        (session_id, user_id)
                    )
                    await conn.commit()
                    logger.info(f"Cleared history for session: {session_id}")
            except Exception as e:
                logger.error(f"Error clearing chat history for session: {session_id}")
                raise CustomException(f"Failed to clear chat history for session: {session_id}", e)

    
    async def get_history(self, session_id: str = "default") -> List[Dict[str, str]]:
        """Get chat history as list of dicts"""
        history = await self.get_chat_history(session_id)
        return [{"role": msg.role, "content": msg.content} for msg in history]
