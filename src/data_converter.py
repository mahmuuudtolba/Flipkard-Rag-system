import pandas as pd
from langchain_core.documents import Document
from src.utils.logger import get_logger
from src.utils.custom_exception import CustomException


logger = get_logger(__name__)

class DataConverter:
    def __init__(self , file_path:str):
        self.file_path = file_path

    def convert(self):
        try:
            logger.info(f"Start converting file at {self.file_path}")
            df = pd.read_csv(self.file_path)[["product_title" , "review"]]
            docs = [
                Document(page_content=row["review"] , metadata = {"product_title" : row["product_title"]} )
                for _ , row in df.iterrows()
            ]

            return docs
        
        except Exception as e:
            logger.error(f"Error while converting {self.file_path}")
            raise CustomException(f"Failed to convert {self.file_path}", e)


    