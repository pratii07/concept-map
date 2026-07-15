import os
from pathlib import Path
from typing import List, Optional

import chromadb
from dotenv import load_dotenv

# Load environment variables from the project root .env file.
BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

# Read ChromaDB local path from environment variables.
CHROMADB_PATH = os.getenv("CHROMADB_PATH", "./chroma_db")

class KnowledgeManager:
    """Manage lesson topics using a ChromaDB collection."""

    def __init__(self) -> None:
        """Initialize ChromaDB persistent client and create or open the knowledge_base collection."""
        chroma_tenant = os.getenv("CHROMADB_TENANT")
        chroma_database = os.getenv("CHROMADB_DATABASE")
        chroma_api_key = os.getenv("CHROMADB_API_KEY")

        if chroma_tenant and chroma_database and chroma_api_key:
            # Connect to hosted Chroma Cloud
            self._client = chromadb.HttpClient(
                host="api.trychroma.com",
                ssl=True,
                tenant=chroma_tenant,
                database=chroma_database,
                headers={"x-chroma-token": chroma_api_key}
            )
            collection_name = "knowledge_base"
        else:
            # Fallback to Local ChromaDB
            db_path = str(BASE_DIR / CHROMADB_PATH)
            self._client = chromadb.PersistentClient(path=db_path)
            collection_name = "knowledge_base_local"
        
        # Use the default local embedding model (since you have freed up space!)
        from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
        embedding_fn = DefaultEmbeddingFunction()
        
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            embedding_function=embedding_fn
        )

    def topic_exists(self, topic: str) -> bool:
        """Return True when the given topic is already stored in the knowledge base."""
        normalized_topic = topic.strip().lower()
        if not normalized_topic:
            return False

        result = self._collection.get(ids=[normalized_topic], include=["metadatas"])
        return bool(result.get("ids") and result["ids"][0])

    def get_topic(self, topic: str) -> Optional[str]:
        """Return the stored lesson text for the topic, or None if it does not exist."""
        normalized_topic = topic.strip().lower()
        if not normalized_topic:
            return None

        result = self._collection.get(ids=[normalized_topic], include=["documents"])
        documents = result.get("documents", [])
        if not documents or not documents[0]:
            return None

        return documents[0]
    def search_similar_lessons(self, query: str, n_results: int = 3) -> List[str]:
        """Return top similar lesson documents for a query using ChromaDB retrieval."""
        normalized_query = query.strip()
        if not normalized_query:
            return []

        result = self._collection.query(
            query_texts=[normalized_query],
            n_results=n_results,
            include=["documents", "metadatas", "distances"],
        )
        documents = result.get("documents", [])
        if not documents or not documents[0]:
            return []

        return [doc for doc in documents[0] if isinstance(doc, str) and doc.strip()]
    def save_topic(self, topic: str, lesson: str) -> None:
        """Store or update lesson content for the given topic in the knowledge base."""
        normalized_topic = topic.strip().lower()
        if not normalized_topic:
            raise ValueError("Topic must not be empty")

        self._collection.upsert(
            ids=[normalized_topic],
            documents=[lesson],
            metadatas=[{"topic": topic.strip()}],
        )

        # Save to S3 bucket if configured
        bucket_name = os.getenv("S3_BUCKET_NAME")
        if bucket_name and bucket_name != "your-bucket-name-here":
            try:
                import boto3
                s3 = boto3.client(
                    's3',
                    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
                    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
                    region_name=os.getenv("AWS_REGION", "us-east-1")
                )
                s3_key = f"topics/{normalized_topic}.txt"
                s3.put_object(
                    Bucket=bucket_name,
                    Key=s3_key,
                    Body=lesson.encode('utf-8')
                )
            except Exception as e:
                print(f"Warning: Failed to save to S3 bucket: {e}")
