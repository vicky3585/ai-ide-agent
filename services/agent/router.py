
import logging
from typing import Optional, Literal
import httpx
from openai import OpenAI, AsyncOpenAI
from config import settings

logger = logging.getLogger(__name__)

ModelType = Literal["planner", "coder", "tester"]


class ModelRouter:
    """Routes LLM requests with LOCAL_FIRST policy"""
    
    def __init__(self):
        self.policy = settings.MODEL_ROUTING_POLICY
        self.vllm_client = None
        self.openai_client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        
        # Try to initialize vLLM client
        if self.policy in ["LOCAL_FIRST", "LOCAL_ONLY"]:
            try:
                self.vllm_client = AsyncOpenAI(
                    api_key="EMPTY",
                    base_url=settings.VLLM_API_BASE
                )
            except Exception as e:
                logger.warning(f"vLLM client initialization failed: {str(e)}")
    
    async def get_completion(
        self,
        prompt: str,
        model_type: ModelType = "coder",
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """Get completion with fallback strategy"""
        
        # Try local first
        if self.policy in ["LOCAL_FIRST", "LOCAL_ONLY"] and self.vllm_client:
            try:
                logger.info(f"[ROUTER] Trying local vLLM for {model_type}")
                response = await self.vllm_client.chat.completions.create(
                    model=settings.VLLM_MODEL,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                result = response.choices[0].message.content
                logger.info(f"[ROUTER] Local vLLM success for {model_type}")
                return result
            except Exception as e:
                logger.warning(f"[ROUTER] Local vLLM failed for {model_type}: {str(e)}")
                if self.policy == "LOCAL_ONLY":
                    raise
        
        # Fallback to OpenAI
        if self.policy in ["LOCAL_FIRST", "CLOUD_ONLY"]:
            try:
                logger.info(f"[ROUTER] Using OpenAI for {model_type}")
                
                # Select appropriate model based on type
                model_map = {
                    "planner": "gpt-3.5-turbo",
                    "coder": "gpt-4-turbo-preview",
                    "tester": "gpt-3.5-turbo"
                }
                model = model_map.get(model_type, "gpt-3.5-turbo")
                
                response = await self.openai_client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                result = response.choices[0].message.content
                logger.info(f"[ROUTER] OpenAI success for {model_type}")
                return result
            except Exception as e:
                logger.error(f"[ROUTER] OpenAI failed for {model_type}: {str(e)}")
                raise
        
        raise Exception(f"No available model for policy {self.policy}")


# Global router instance
_router = ModelRouter()


async def get_llm_completion(
    prompt: str,
    model_type: ModelType = "coder",
    temperature: float = 0.7,
    max_tokens: int = 2000
) -> str:
    """Convenience function for getting completions"""
    return await _router.get_completion(prompt, model_type, temperature, max_tokens)
