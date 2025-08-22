from flask import render_template , Flask , request , Response
from prometheus_client import Counter , generate_latest
from flipkart.data_ingestion import DataIngester
from flipkart.rag_chain import RAGChainBuilder
from flipkart.config import get_settings

settings = get_settings()


REQUEST_COUNTER = Counter("http_requests_total" , "Total HTTP Request")
RESPONSE_COUNTER = Counter("get_response_total" , "Number of times /get was called")
TOKEN_SENT_COUNTER = Counter(
    "rag_tokens_sent_total",
    "Total number of tokens sent to the model"
)

TOKEN_RECEIVED_COUNTER = Counter(
    "rag_tokens_received_total",
    "Total number of tokens received from the model"
)

def create_app():
    
    app = Flask(__name__)
    
    vector_store = DataIngester().ingest(load_existing=True)
    rag_chain = RAGChainBuilder(vector_store=vector_store).build_chain()
    
    @app.route("/")
    def index():
        REQUEST_COUNTER.inc()
        return render_template("index.html")
    

    @app.route("/get" , methods = ["POST"])
    def get_response():
        
        user_input = request.form["msg"]

        response = rag_chain.invoke(
            {"input" : user_input} ,
            config={"configurable" : {"session_id" :"user-session"}}
        )["answer"]


        # to do list
        # print("------ Response  ------" , response)
        # print(response['usage'].get('output_tokens' , 0))

        RESPONSE_COUNTER.inc()
        return response
    
    @app.route("/metrics")
    def metrics():
        return Response(generate_latest() , mimetype="text/plain")
    
    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host = "0.0.0.0" , port = 5000 , debug=True)
