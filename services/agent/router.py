
import logging
from typing import Optional, Literal
import httpx
from openai import OpenAI, AsyncOpenAI
from config import settings
import asyncio

logger = logging.getLogger(__name__)

ModelType = Literal["planner", "coder", "tester"]


class ModelRouter:
    """
    Routes LLM requests with configurable policy
    Supports LOCAL_FIRST (try vLLM, fallback to OpenAI), 
    LOCAL_ONLY (vLLM only), and CLOUD_ONLY (OpenAI only)
    """
    
    def __init__(self):
        self.policy = settings.MODEL_ROUTING_POLICY
        self.vllm_client = None
        self.openai_client = None
        self.vllm_available = False
        self.max_retries = 2
        self.retry_delay = 1.0  # seconds
        
        # Initialize OpenAI client if needed
        if self.policy in ["LOCAL_FIRST", "CLOUD_ONLY"]:
            if settings.OPENAI_API_KEY and settings.OPENAI_API_KEY != "":
                try:
                    self.openai_client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
                    logger.info("[ROUTER] OpenAI client initialized")
                except Exception as e:
                    logger.warning(f"[ROUTER] OpenAI client initialization failed: {str(e)}")
        
        # Initialize vLLM client if needed
        if self.policy in ["LOCAL_FIRST", "LOCAL_ONLY"]:
            try:
                self.vllm_client = AsyncOpenAI(
                    api_key="EMPTY",
                    base_url=settings.VLLM_API_BASE,
                    timeout=30.0
                )
                self.vllm_available = True
                logger.info(f"[ROUTER] vLLM client initialized at {settings.VLLM_API_BASE}")
            except Exception as e:
                logger.warning(f"[ROUTER] vLLM client initialization failed: {str(e)}")
                if self.policy == "LOCAL_ONLY":
                    logger.error("[ROUTER] LOCAL_ONLY mode but vLLM unavailable!")
    
    async def get_completion(
        self,
        prompt: str,
        model_type: ModelType = "coder",
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """
        Get completion with fallback strategy and retry logic
        
        Args:
            prompt: The prompt to send to the model
            model_type: Type of model task (planner, coder, tester)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
        
        Returns:
            Generated text completion
        
        Raises:
            Exception: If all attempts fail
        """
        
        # Try local first (with retries)
        if self.policy in ["LOCAL_FIRST", "LOCAL_ONLY"] and self.vllm_client:
            for attempt in range(self.max_retries):
                try:
                    logger.info(f"[ROUTER] Trying local vLLM for {model_type} (attempt {attempt + 1}/{self.max_retries})")
                    response = await self.vllm_client.chat.completions.create(
                        model=settings.VLLM_MODEL,
                        messages=[{"role": "user", "content": prompt}],
                        temperature=temperature,
                        max_tokens=max_tokens
                    )
                    result = response.choices[0].message.content
                    logger.info(f"[ROUTER] ✅ Local vLLM success for {model_type}")
                    return result
                except Exception as e:
                    logger.warning(f"[ROUTER] ⚠️  Local vLLM attempt {attempt + 1} failed for {model_type}: {str(e)}")
                    
                    if attempt < self.max_retries - 1:
                        await asyncio.sleep(self.retry_delay)
                    elif self.policy == "LOCAL_ONLY":
                        logger.error(f"[ROUTER] ❌ LOCAL_ONLY mode: all vLLM attempts failed")
                        raise Exception(f"vLLM inference failed after {self.max_retries} attempts: {str(e)}")
        
        # Fallback to OpenAI (with retries)
        if self.policy in ["LOCAL_FIRST", "CLOUD_ONLY"] and self.openai_client:
            for attempt in range(self.max_retries):
                try:
                    logger.info(f"[ROUTER] Using OpenAI for {model_type} (attempt {attempt + 1}/{self.max_retries})")
                    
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
                    logger.info(f"[ROUTER] ✅ OpenAI success for {model_type}")
                    return result
                except Exception as e:
                    logger.warning(f"[ROUTER] ⚠️  OpenAI attempt {attempt + 1} failed for {model_type}: {str(e)}")
                    
                    if attempt < self.max_retries - 1:
                        await asyncio.sleep(self.retry_delay)
                    else:
                        logger.error(f"[ROUTER] ❌ All OpenAI attempts failed for {model_type}")
                        raise Exception(f"OpenAI inference failed after {self.max_retries} attempts: {str(e)}")
        
        # No client available
        error_msg = f"No available model for policy {self.policy}"
        if self.policy in ["LOCAL_FIRST", "CLOUD_ONLY"] and not self.openai_client:
            error_msg += " (OpenAI client not initialized - check OPENAI_API_KEY)"
        if self.policy in ["LOCAL_FIRST", "LOCAL_ONLY"] and not self.vllm_client:
            error_msg += " (vLLM client not initialized - check VLLM_API_BASE)"
        
        logger.error(f"[ROUTER] ❌ {error_msg}")
        raise Exception(error_msg)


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
