
import logging
from typing import List, Dict, Optional
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector
from openai import OpenAI
from config import settings

logger = logging.getLogger(__name__)

Base = declarative_base()


class Memory(Base):
    """Memory storage with vector embeddings"""
    __tablename__ = "agent_memory"
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False, index=True)
    content = Column(Text, nullable=False)
    embedding = Column(Vector(1536))  # OpenAI embedding dimension
    metadata = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class PGVectorStore:
    """Vector store for agent memory using pgvector"""
    
    def __init__(self):
        self.engine = create_engine(settings.DATABASE_URL.replace('+asyncpg', ''))
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
    
    def _get_embedding(self, text: str) -> List[float]:
        """Get embedding from OpenAI"""
        try:
            response = self.openai_client.embeddings.create(
                input=text,
                model="text-embedding-ada-002"
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"Embedding error: {str(e)}")
            # Return zero vector as fallback
            return [0.0] * 1536
    
    def insert(self, user_id: int, content: str, metadata: Optional[str] = None):
        """Insert memory with embedding"""
        try:
            embedding = self._get_embedding(content)
            session = self.Session()
            
            memory = Memory(
                user_id=user_id,
                content=content,
                embedding=embedding,
                metadata=metadata
            )
            session.add(memory)
            session.commit()
            session.close()
            
            logger.info(f"Inserted memory for user {user_id}")
        except Exception as e:
            logger.error(f"Insert error: {str(e)}")
    
    def retrieve(
        self,
        user_id: int,
        query: str,
        limit: int = 5
    ) -> List[Dict]:
        """Retrieve similar memories using vector search"""
        try:
            query_embedding = self._get_embedding(query)
            session = self.Session()
            
            # Use pgvector's <-> operator for L2 distance
            results = session.query(Memory).filter(
                Memory.user_id == user_id
            ).order_by(
                Memory.embedding.l2_distance(query_embedding)
            ).limit(limit).all()
            
            memories = []
            for result in results:
                memories.append({
                    "id": result.id,
                    "content": result.content,
                    "metadata": result.metadata,
                    "created_at": result.created_at.isoformat()
                })
            
            session.close()
            logger.info(f"Retrieved {len(memories)} memories for user {user_id}")
            return memories
        except Exception as e:
            logger.error(f"Retrieve error: {str(e)}")
            return []


# Global store instance
vector_store = PGVectorStore()
