from langchain_huggingface import HuggingFaceEndpointEmbeddings
from src.data_converter import DataConverter
from src.config import get_settings
from huggingface_hub import login
from langchain_postgres.vectorstores import PGVector
from src.database import get_connection_string
from src.utils.logger import get_logger
from src.utils.custom_exception import CustomException


logger = get_logger(__name__)
settings = get_settings()

class DataIngester:

    def __init__(self):

        login(token=settings.HUGGINGFACE_HUB_TOKEN)

        self.embedding = HuggingFaceEndpointEmbeddings(
            model=settings.EMBEDDING_MODEL 
        )
        
        self.vstore = PGVector(
            embeddings=self.embedding,
            collection_name="flipkart_reviews",
            connection=get_connection_string(),
        )

    def ingest(self , load_existing=True):
        try:
            logger.info("Start ingesting the data into documents ...")
            if load_existing:
                return self.vstore
            
            docs = DataConverter("data/flipkart_product_review.csv").convert()
            # save to langchain_pg_embedding table
            self.vstore.add_documents(docs)

            return self.vstore
        
        except Exception as e:
            logger.error(f"Error ingesting the data into documents")
            raise CustomException(f"Failed to ingest the data into documents", e)

