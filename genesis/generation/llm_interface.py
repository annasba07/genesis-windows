"""
LLM Interface for generating Genesis simulation code from natural language descriptions.
"""

import json
import os
import re
import time
from abc import ABC, abstractmethod
from enum import Enum
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass

import genesis as gs
from .simulation_spec import SimulationSpec
from .utils.windows_compat import is_windows

class LLMProvider(Enum):
    """Supported LLM providers"""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    LOCAL = "local"
    HUGGINGFACE = "huggingface"

@dataclass
class LLMConfig:
    """Configuration for LLM providers"""
    provider: LLMProvider
    model: str
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 4000
    timeout: int = 30

class BaseLLMProvider(ABC):
    """Abstract base class for LLM providers"""
    
    def __init__(self, config: LLMConfig):
        self.config = config
    
    @abstractmethod
    def generate_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate a response from the LLM"""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the LLM provider is available and configured"""
        pass

class OpenAIProvider(BaseLLMProvider):
    """OpenAI GPT provider"""
    
    def __init__(self, config: LLMConfig):
        super().__init__(config)
        try:
            import openai
            self.client = openai.OpenAI(
                api_key=config.api_key or os.getenv("OPENAI_API_KEY"),
                base_url=config.base_url
            )
        except ImportError:
            gs.logger.warning("OpenAI package not installed. Install with: pip install openai")
            self.client = None
    
    def generate_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        if not self.client:
            raise RuntimeError("OpenAI client not available")
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        response = self.client.chat.completions.create(
            model=self.config.model,
            messages=messages,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
            timeout=self.config.timeout
        )
        
        return response.choices[0].message.content
    
    def is_available(self) -> bool:
        return self.client is not None and (
            self.config.api_key or os.getenv("OPENAI_API_KEY")
        )

class AnthropicProvider(BaseLLMProvider):
    """Anthropic Claude provider"""
    
    def __init__(self, config: LLMConfig):
        super().__init__(config)
        try:
            import anthropic
            self.client = anthropic.Anthropic(
                api_key=config.api_key or os.getenv("ANTHROPIC_API_KEY")
            )
        except ImportError:
            gs.logger.warning("Anthropic package not installed. Install with: pip install anthropic")
            self.client = None
    
    def generate_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        if not self.client:
            raise RuntimeError("Anthropic client not available")
        
        message = self.client.messages.create(
            model=self.config.model,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature,
            system=system_prompt or "",
            messages=[{"role": "user", "content": prompt}]
        )
        
        return message.content[0].text
    
    def is_available(self) -> bool:
        return self.client is not None and (
            self.config.api_key or os.getenv("ANTHROPIC_API_KEY")
        )

class LocalProvider(BaseLLMProvider):
    """Local LLM provider (e.g., Ollama, vLLM)"""
    
    def __init__(self, config: LLMConfig):
        super().__init__(config)
        self.base_url = config.base_url or "http://localhost:11434"
    
    def generate_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        try:
            import requests
            
            full_prompt = prompt
            if system_prompt:
                full_prompt = f"{system_prompt}\n\n{prompt}"
            
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.config.model,
                    "prompt": full_prompt,
                    "stream": False,
                    "options": {
                        "temperature": self.config.temperature,
                        "num_predict": self.config.max_tokens
                    }
                },
                timeout=self.config.timeout
            )
            response.raise_for_status()
            return response.json()["response"]
            
        except Exception as e:
            raise RuntimeError(f"Local LLM request failed: {e}")
    
    def is_available(self) -> bool:
        try:
            import requests
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except:
            return False

class LLMInterface:
    """Main interface for interacting with LLMs for simulation generation"""
    
    def __init__(self, config: Optional[LLMConfig] = None):
        if config is None:
            # Auto-detect available provider
            config = self._auto_detect_provider()
        
        self.config = config
        self.provider = self._create_provider(config)
        
        if not self.provider.is_available():
            gs.logger.warning(f"LLM provider {config.provider.value} is not available")
    
    def _auto_detect_provider(self) -> LLMConfig:
        """Auto-detect and configure the best available LLM provider"""
        
        # Try OpenAI first
        if os.getenv("OPENAI_API_KEY"):
            return LLMConfig(
                provider=LLMProvider.OPENAI,
                model="gpt-4-turbo-preview"
            )
        
        # Try Anthropic
        if os.getenv("ANTHROPIC_API_KEY"):
            return LLMConfig(
                provider=LLMProvider.ANTHROPIC,
                model="claude-3-haiku-20240307"
            )
        
        # Try local Ollama
        try:
            import requests
            
            # Windows firewall can block localhost requests
            ollama_hosts = ["http://localhost:11434", "http://127.0.0.1:11434"] if is_windows() else ["http://localhost:11434"]
            
            for base_url in ollama_hosts:
                try:
                    response = requests.get(f"{base_url}/api/tags", timeout=5)
                    if response.status_code == 200:
                        models = response.json().get("models", [])
                        if models:
                            # Prefer coding models
                            for model in models:
                                name = model["name"].lower()
                                if any(keyword in name for keyword in ["codellama", "code", "coder"]):
                                    return LLMConfig(
                                        provider=LLMProvider.LOCAL,
                                        model=model["name"],
                                        base_url=base_url
                                    )
                            # Fallback to first available model
                            return LLMConfig(
                                provider=LLMProvider.LOCAL,
                                model=models[0]["name"],
                                base_url=base_url
                            )
                        break
                except:
                    continue
        except:
            pass
        
        # Default fallback (will not be available but provides structure)
        gs.logger.warning("No LLM provider detected. Please configure OpenAI, Anthropic, or local LLM.")
        return LLMConfig(
            provider=LLMProvider.OPENAI,
            model="gpt-4-turbo-preview"
        )
    
    def _create_provider(self, config: LLMConfig) -> BaseLLMProvider:
        """Create the appropriate LLM provider"""
        if config.provider == LLMProvider.OPENAI:
            return OpenAIProvider(config)
        elif config.provider == LLMProvider.ANTHROPIC:
            return AnthropicProvider(config)
        elif config.provider == LLMProvider.LOCAL:
            return LocalProvider(config)
        else:
            raise ValueError(f"Unsupported LLM provider: {config.provider}")
    
    def generate_simulation_code(self, description: str, system_prompt: str) -> str:
        """Generate Genesis simulation code from natural language description"""
        if not self.provider.is_available():
            raise RuntimeError("No LLM provider available")
        
        full_prompt = f"""
Description: {description}

Please generate complete Genesis simulation code that creates this simulation.
The code should be executable and include all necessary imports, scene setup, entity creation, and basic simulation loop.

Focus on:
1. Using appropriate physics solvers for the described entities
2. Setting realistic material properties
3. Proper spatial positioning of objects
4. Including visualization setup

Return only the Python code, no explanations.
"""
        
        response = self.provider.generate_response(full_prompt, system_prompt)
        return self._extract_code_from_response(response)
    
    def _extract_code_from_response(self, response: str) -> str:
        """Extract Python code from LLM response"""
        # Look for code blocks
        code_pattern = r'```python\n(.*?)\n```'
        matches = re.findall(code_pattern, response, re.DOTALL)
        
        if matches:
            return matches[0].strip()
        
        # If no code blocks, try to find code-like content
        lines = response.split('\n')
        code_lines = []
        in_code = False
        
        for line in lines:
            if any(keyword in line for keyword in ['import', 'def ', 'class ', 'gs.', 'scene.']):
                in_code = True
            if in_code:
                code_lines.append(line)
        
        if code_lines:
            return '\n'.join(code_lines).strip()
        
        # Fallback: return the entire response
        return response.strip()
    
    def is_available(self) -> bool:
        """Check if the LLM interface is ready to use"""
        return self.provider.is_available()
    
    def get_provider_info(self) -> Dict[str, Any]:
        """Get information about the current LLM provider"""
        return {
            "provider": self.config.provider.value,
            "model": self.config.model,
            "available": self.provider.is_available(),
            "temperature": self.config.temperature
        }