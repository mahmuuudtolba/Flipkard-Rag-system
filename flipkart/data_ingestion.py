from langchain_astradb import AstraDBVectorStore
from langchain_huggingface import HuggingFaceEndpointEmbeddings
from flipkart.data_converter import DataConverter
from flipkart.config import get_settings
from huggingface_hub import login

settings = get_settings()


class DataIngester:

    def __init__(self):

        login(token=settings.HUGGINGFACE_HUB_TOKEN)

        self.embedding = HuggingFaceEndpointEmbeddings(
            model=settings.EMBEDDING_MODEL 
        )
        
        self.vstore = AstraDBVectorStore(
            embedding=self.embedding , 
            collection_name="flipkart_database",
            api_endpoint=settings.ASTRA_DB_API_ENDPOINT,
            token=settings.ASTRA_DB_APPLICATION_TOKEN,
            namespace=settings.ASTRA_DB_KEYSPACE
        )


    def ingest(self , load_existing=True):
        if load_existing:
            return self.vstore
        
        docs = DataConverter("data/flipkart_product_review.csv").convert()

        self.vstore.add_documents(docs)

        return self.vstore