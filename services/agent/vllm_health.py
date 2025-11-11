"""
vLLM Health Check and Management Module
Provides utilities to check vLLM service health and availability
"""

import logging
import httpx
from typing import Dict, Optional
from config import settings

logger = logging.getLogger(__name__)


class VLLMHealthChecker:
    """Health checker for vLLM service"""
    
    def __init__(self):
        self.base_url = settings.VLLM_API_BASE.replace("/v1", "")
        self.timeout = 5.0
    
    async def check_health(self) -> bool:
        """
        Check if vLLM service is healthy
        Returns: True if healthy, False otherwise
        """
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/health",
                    timeout=self.timeout
                )
                return response.status_code == 200
        except Exception as e:
            logger.warning(f"vLLM health check failed: {str(e)}")
            return False
    
    async def check_models(self) -> Optional[Dict]:
        """
        Check available models from vLLM
        Returns: Model info dict or None if unavailable
        """
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{settings.VLLM_API_BASE}/models",
                    timeout=self.timeout
                )
                if response.status_code == 200:
                    return response.json()
                return None
        except Exception as e:
            logger.warning(f"vLLM models check failed: {str(e)}")
            return None
    
    async def get_status(self) -> Dict:
        """
        Get comprehensive status of vLLM service
        Returns: Status dictionary with health, models, and availability info
        """
        is_healthy = await self.check_health()
        models = await self.check_models() if is_healthy else None
        
        status = {
            "available": is_healthy,
            "healthy": is_healthy,
            "endpoint": self.base_url,
            "models": models,
            "routing_policy": settings.MODEL_ROUTING_POLICY
        }
        
        return status
    
    async def test_inference(self, test_prompt: str = "Hello, how are you?") -> Optional[str]:
        """
        Test inference with a simple prompt
        Returns: Response text or None if failed
        """
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{settings.VLLM_API_BASE}/chat/completions",
                    json={
                        "model": settings.VLLM_MODEL,
                        "messages": [{"role": "user", "content": test_prompt}],
                        "max_tokens": 50,
                        "temperature": 0.7
                    },
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return data["choices"][0]["message"]["content"]
                return None
        except Exception as e:
            logger.error(f"vLLM inference test failed: {str(e)}")
            return None


# Global instance
_health_checker = VLLMHealthChecker()


async def check_vllm_health() -> bool:
    """Convenience function to check vLLM health"""
    return await _health_checker.check_health()


async def get_vllm_status() -> Dict:
    """Convenience function to get vLLM status"""
    return await _health_checker.get_status()


async def test_vllm_inference(prompt: str = "Hello, how are you?") -> Optional[str]:
    """Convenience function to test vLLM inference"""
    return await _health_checker.test_inference(prompt)
