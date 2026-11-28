from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_community.retrievers import BM25Retriever
from langchain_classic.retrievers import EnsembleRetriever
from langchain_community.document_loaders import Docx2txtLoader, DirectoryLoader
from langchain_core.documents import Document

from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

embedding_model = HuggingFaceEmbeddings(
        model_name="BAAI/bge-small-en-v1.5",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True}
    )

BASE_DIR = Path(__file__).resolve().parent

knowledge_path = BASE_DIR.parent/"knowledge_source"

CONTEXT_PATH = Path(__file__).resolve().parent / "context.json"

def embedding_generator():

    documents = DirectoryLoader(str(knowledge_path), glob="**/*.docx", loader_cls=Docx2txtLoader)
    docs = documents.load()

    split = RecursiveCharacterTextSplitter(chunk_size=700, chunk_overlap=150)
    chunks = split.split_documents(docs)

    vector_store = InMemoryVectorStore.from_documents(documents=chunks, embedding=embedding_model)
    bm25_retriver = BM25Retriever.from_documents(chunks, k=5)

    vector_store.dump(str(CONTEXT_PATH))

    return{
        "message" : "sucessefully embedding"
    }



def embedding_retival(query) -> dict:

    vector_store = InMemoryVectorStore.load(str(CONTEXT_PATH), embedding=embedding_model)

    retriver = vector_store.as_retriever(search_kwargs = {"k" : 5})

    texts = [doc["text"] for doc in vector_store.store.values()]
    bm25 = BM25Retriever.from_texts(texts, k=5)

    hybrid = EnsembleRetriever(
        retrievers = [retriver, bm25],
        weights = [0.5, 0.5]
    )

    documents = hybrid.invoke(query)[:5]

    context = "\n\n".join(doc.page_content for doc in documents)

    return {
        "retrival_documents" : [context]
    }