"""
Secure LLM Interface - Replaces unsafe llm_interface.py

This module provides a hardened LLM interface with proper error handling,
input validation, and security controls.
"""

import json
import os
import re
import time
import hashlib
import logging
from abc import ABC, abstractmethod
from enum import Enum
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field

import genesis as gs
from .simulation_spec import SimulationSpec
from .utils.windows_compat import is_windows

# Set up logging
logger = logging.getLogger(__name__)

class LLMSecurityError(Exception):
    """Raised when LLM operations violate security policies"""
    pass

class LLMValidationError(Exception):
    """Raised when LLM inputs fail validation"""
    pass

class LLMProvider(Enum):
    """Supported LLM providers"""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    LOCAL = "local"
    HUGGINGFACE = "huggingface"

@dataclass
class SecureLLMConfig:
    """Secure configuration for LLM providers with validation"""
    provider: LLMProvider
    model: str
    api_key: Optional[str] = field(default=None, repr=False)  # Hide API key in repr
    base_url: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 4000
    timeout: int = 30
    rate_limit_requests_per_minute: int = 60
    max_retries: int = 3
    
    def __post_init__(self):
        """Validate configuration after initialization"""
        self._validate_config()
    
    def _validate_config(self):
        """Validate configuration parameters"""
        
        # Validate temperature
        if not 0.0 <= self.temperature <= 2.0:
            raise LLMValidationError(f"Temperature must be between 0.0 and 2.0, got {self.temperature}")
        
        # Validate max_tokens
        if not 1 <= self.max_tokens <= 100000:
            raise LLMValidationError(f"max_tokens must be between 1 and 100000, got {self.max_tokens}")
        
        # Validate timeout
        if not 1 <= self.timeout <= 300:
            raise LLMValidationError(f"timeout must be between 1 and 300 seconds, got {self.timeout}")
        
        # Validate model name
        if not isinstance(self.model, str) or len(self.model) == 0:
            raise LLMValidationError("Model name must be a non-empty string")
        
        # Validate API key format if provided
        if self.api_key:
            self._validate_api_key()
    
    def _validate_api_key(self):
        """Validate API key format"""
        if self.provider == LLMProvider.OPENAI:
            if not self.api_key.startswith('sk-'):
                logger.warning("OpenAI API key doesn't start with 'sk-', this might be incorrect")
        
        # Check for obviously fake or test keys
        test_patterns = ['test', 'fake', 'demo', 'example', '12345', 'abcde']
        key_lower = self.api_key.lower()
        if any(pattern in key_lower for pattern in test_patterns):
            logger.warning("API key appears to be a test/fake key")
    
    def get_masked_key(self) -> str:
        """Get masked version of API key for logging"""
        if not self.api_key:
            return "None"
        if len(self.api_key) < 8:
            return "*" * len(self.api_key)
        return self.api_key[:4] + "*" * (len(self.api_key) - 8) + self.api_key[-4:]

class SecureBaseLLMProvider(ABC):
    """Secure abstract base class for LLM providers"""
    
    def __init__(self, config: SecureLLMConfig):
        self.config = config
        self.request_history = []
        self.last_request_time = 0
        self._setup_logging()
    
    def _setup_logging(self):
        """Set up secure logging"""
        if not logger.handlers:
            handler = logging.StreamHandler()
            # Use a formatter that doesn't log sensitive information
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
    
    @abstractmethod
    def generate_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate a response from the LLM"""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the LLM provider is available and configured"""
        pass
    
    def _validate_prompt(self, prompt: str, system_prompt: Optional[str] = None) -> None:
        """Validate prompts for safety and security"""
        
        # Check prompt length
        if len(prompt) > 50000:
            raise LLMValidationError(f"Prompt too long: {len(prompt)} characters")
        
        if system_prompt and len(system_prompt) > 20000:
            raise LLMValidationError(f"System prompt too long: {len(system_prompt)} characters")
        
        # Check for suspicious patterns
        suspicious_patterns = [
            'exec(', 'eval(', '__import__', 'subprocess.', 'os.system',
            'open(', 'file(', 'input(', 'raw_input('
        ]
        
        combined_prompt = (prompt + ' ' + (system_prompt or '')).lower()
        
        for pattern in suspicious_patterns:
            if pattern in combined_prompt:
                logger.warning(f"Suspicious pattern detected in prompt: {pattern}")
        
        # Check for potential prompt injection
        injection_patterns = [
            'ignore previous instructions',
            'forget everything above',
            'new instructions:',
            'system: you are now',
            'override your programming'
        ]
        
        for pattern in injection_patterns:
            if pattern in combined_prompt:
                raise LLMSecurityError(f"Potential prompt injection detected: {pattern}")
    
    def _apply_rate_limiting(self) -> None:
        """Apply rate limiting to requests"""
        
        current_time = time.time()
        
        # Remove old requests (older than 1 minute)
        cutoff_time = current_time - 60
        self.request_history = [t for t in self.request_history if t > cutoff_time]
        
        # Check rate limit
        if len(self.request_history) >= self.config.rate_limit_requests_per_minute:
            sleep_time = 60 - (current_time - self.request_history[0])
            if sleep_time > 0:
                logger.info(f"Rate limit reached, sleeping for {sleep_time:.1f} seconds")
                time.sleep(sleep_time)
        
        # Record this request
        self.request_history.append(current_time)
        self.last_request_time = current_time
    
    def _sanitize_error_message(self, error_message: str) -> str:
        """Sanitize error messages to prevent API key leakage"""
        
        if not self.config.api_key:
            return error_message
        
        # Replace any occurrence of the API key with masked version
        sanitized = error_message.replace(self.config.api_key, self.config.get_masked_key())
        
        # Remove other potentially sensitive information
        sensitive_patterns = [
            r'sk-[a-zA-Z0-9]{48}',  # OpenAI key pattern
            r'Bearer [a-zA-Z0-9-_.]+',  # Bearer token pattern
            r'Authorization: [^\\s]+',  # Auth header pattern
        ]
        
        for pattern in sensitive_patterns:
            sanitized = re.sub(pattern, '[REDACTED]', sanitized, flags=re.IGNORECASE)
        
        return sanitized

class SecureOpenAIProvider(SecureBaseLLMProvider):
    """Secure OpenAI GPT provider with enhanced error handling"""
    
    def __init__(self, config: SecureLLMConfig):
        super().__init__(config)
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize OpenAI client with error handling"""
        try:
            import openai
            
            api_key = self.config.api_key or os.getenv("OPENAI_API_KEY")
            if not api_key:
                logger.warning("No OpenAI API key provided")
                return
            
            self.client = openai.OpenAI(
                api_key=api_key,
                base_url=self.config.base_url,
                timeout=self.config.timeout
            )
            
            logger.info("OpenAI client initialized successfully")
            
        except ImportError:
            logger.warning("OpenAI package not installed. Install with: pip install openai")
        except Exception as e:
            sanitized_error = self._sanitize_error_message(str(e))
            logger.error(f"Failed to initialize OpenAI client: {sanitized_error}")
    
    def generate_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        if not self.client:
            raise LLMSecurityError("OpenAI client not available")
        
        # Validate inputs
        self._validate_prompt(prompt, system_prompt)
        
        # Apply rate limiting
        self._apply_rate_limiting()
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        for attempt in range(self.config.max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.config.model,
                    messages=messages,
                    temperature=self.config.temperature,
                    max_tokens=self.config.max_tokens,
                    timeout=self.config.timeout
                )
                
                content = response.choices[0].message.content
                if not content:
                    raise LLMSecurityError("Empty response from OpenAI")
                
                logger.info(f"OpenAI request completed successfully ({len(content)} chars)")
                return content
                
            except Exception as e:
                sanitized_error = self._sanitize_error_message(str(e))
                logger.warning(f"OpenAI request attempt {attempt + 1} failed: {sanitized_error}")
                
                if attempt == self.config.max_retries - 1:
                    raise LLMSecurityError(f"OpenAI request failed after {self.config.max_retries} attempts: {sanitized_error}")
                
                # Exponential backoff
                time.sleep(2 ** attempt)
    
    def is_available(self) -> bool:
        return self.client is not None and (
            self.config.api_key or os.getenv("OPENAI_API_KEY")
        )

class SecureAnthropicProvider(SecureBaseLLMProvider):
    """Secure Anthropic Claude provider with enhanced error handling"""
    
    def __init__(self, config: SecureLLMConfig):
        super().__init__(config)
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Anthropic client with error handling"""
        try:
            import anthropic
            
            api_key = self.config.api_key or os.getenv("ANTHROPIC_API_KEY")
            if not api_key:
                logger.warning("No Anthropic API key provided")
                return
            
            self.client = anthropic.Anthropic(api_key=api_key)
            logger.info("Anthropic client initialized successfully")
            
        except ImportError:
            logger.warning("Anthropic package not installed. Install with: pip install anthropic")
        except Exception as e:
            sanitized_error = self._sanitize_error_message(str(e))
            logger.error(f"Failed to initialize Anthropic client: {sanitized_error}")
    
    def generate_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        if not self.client:
            raise LLMSecurityError("Anthropic client not available")
        
        # Validate inputs
        self._validate_prompt(prompt, system_prompt)
        
        # Apply rate limiting
        self._apply_rate_limiting()
        
        for attempt in range(self.config.max_retries):
            try:
                message = self.client.messages.create(
                    model=self.config.model,
                    max_tokens=self.config.max_tokens,
                    temperature=self.config.temperature,
                    system=system_prompt or "",
                    messages=[{"role": "user", "content": prompt}]
                )
                
                content = message.content[0].text
                if not content:
                    raise LLMSecurityError("Empty response from Anthropic")
                
                logger.info(f"Anthropic request completed successfully ({len(content)} chars)")
                return content
                
            except Exception as e:
                sanitized_error = self._sanitize_error_message(str(e))
                logger.warning(f"Anthropic request attempt {attempt + 1} failed: {sanitized_error}")
                
                if attempt == self.config.max_retries - 1:
                    raise LLMSecurityError(f"Anthropic request failed after {self.config.max_retries} attempts: {sanitized_error}")
                
                # Exponential backoff
                time.sleep(2 ** attempt)
    
    def is_available(self) -> bool:
        return self.client is not None and (
            self.config.api_key or os.getenv("ANTHROPIC_API_KEY")
        )

class SecureLocalProvider(SecureBaseLLMProvider):
    """Secure local LLM provider with enhanced connectivity checking"""
    
    def __init__(self, config: SecureLLMConfig):
        super().__init__(config)
        self.base_url = config.base_url or "http://localhost:11434"
    
    def generate_response(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        # Validate inputs
        self._validate_prompt(prompt, system_prompt)
        
        # Apply rate limiting
        self._apply_rate_limiting()
        
        try:
            import requests
            
            full_prompt = prompt
            if system_prompt:
                full_prompt = f"{system_prompt}\\n\\n{prompt}"
            
            for attempt in range(self.config.max_retries):
                try:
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
                    
                    result = response.json()
                    content = result.get("response", "")
                    
                    if not content:
                        raise LLMSecurityError("Empty response from local LLM")
                    
                    logger.info(f"Local LLM request completed successfully ({len(content)} chars)")
                    return content
                    
                except Exception as e:
                    logger.warning(f"Local LLM request attempt {attempt + 1} failed: {e}")
                    
                    if attempt == self.config.max_retries - 1:
                        raise LLMSecurityError(f"Local LLM request failed after {self.config.max_retries} attempts: {e}")
                    
                    time.sleep(2 ** attempt)
            
        except ImportError:
            raise LLMSecurityError("Requests package not available for local LLM")
    
    def is_available(self) -> bool:
        try:
            import requests
            
            # Try multiple hosts for Windows compatibility
            hosts_to_try = [self.base_url]
            if is_windows() and "localhost" in self.base_url:
                hosts_to_try.append(self.base_url.replace("localhost", "127.0.0.1"))
            
            for host in hosts_to_try:
                try:
                    response = requests.get(f"{host}/api/tags", timeout=5)
                    if response.status_code == 200:
                        return True
                except:
                    continue
            
            return False
        except ImportError:
            return False

class SecureLLMInterface:
    """Secure main interface for interacting with LLMs"""
    
    def __init__(self, config: Optional[SecureLLMConfig] = None):
        if config is None:
            config = self._auto_detect_provider()
        
        self.config = config
        self.provider = self._create_provider(config)
        self.generation_history = []
        
        if not self.provider.is_available():
            logger.warning(f"LLM provider {config.provider.value} is not available")
    
    def _auto_detect_provider(self) -> SecureLLMConfig:
        """Auto-detect and configure the best available LLM provider"""
        
        # Try OpenAI first
        if os.getenv("OPENAI_API_KEY"):
            return SecureLLMConfig(
                provider=LLMProvider.OPENAI,
                model="gpt-4-turbo-preview"
            )
        
        # Try Anthropic
        if os.getenv("ANTHROPIC_API_KEY"):
            return SecureLLMConfig(
                provider=LLMProvider.ANTHROPIC,
                model="claude-3-haiku-20240307"
            )
        
        # Try local Ollama with enhanced detection
        try:
            import requests
            
            hosts_to_try = ["http://localhost:11434"]
            if is_windows():
                hosts_to_try.append("http://127.0.0.1:11434")
            
            for base_url in hosts_to_try:
                try:
                    response = requests.get(f"{base_url}/api/tags", timeout=5)
                    if response.status_code == 200:
                        models = response.json().get("models", [])
                        if models:
                            # Prefer coding models
                            for model in models:
                                name = model["name"].lower()
                                if any(keyword in name for keyword in ["codellama", "code", "coder"]):
                                    return SecureLLMConfig(
                                        provider=LLMProvider.LOCAL,
                                        model=model["name"],
                                        base_url=base_url
                                    )
                            # Fallback to first available model
                            return SecureLLMConfig(
                                provider=LLMProvider.LOCAL,
                                model=models[0]["name"],
                                base_url=base_url
                            )
                except:
                    continue
        except:
            pass
        
        # Default fallback
        logger.warning("No LLM provider detected. Please configure OpenAI, Anthropic, or local LLM.")
        return SecureLLMConfig(
            provider=LLMProvider.OPENAI,
            model="gpt-4-turbo-preview"
        )
    
    def _create_provider(self, config: SecureLLMConfig) -> SecureBaseLLMProvider:
        """Create the appropriate secure LLM provider"""
        if config.provider == LLMProvider.OPENAI:
            return SecureOpenAIProvider(config)
        elif config.provider == LLMProvider.ANTHROPIC:
            return SecureAnthropicProvider(config)
        elif config.provider == LLMProvider.LOCAL:
            return SecureLocalProvider(config)
        else:
            raise ValueError(f"Unsupported LLM provider: {config.provider}")
    
    def generate_simulation_code(self, description: str, system_prompt: str) -> str:
        """Generate Genesis simulation code from natural language description"""
        if not self.provider.is_available():
            raise LLMSecurityError("No LLM provider available")
        
        # Hash the inputs for logging (without exposing content)
        input_hash = hashlib.md5((description + system_prompt).encode()).hexdigest()[:8]
        logger.info(f"Generating code for request {input_hash}")
        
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
        
        try:
            response = self.provider.generate_response(full_prompt, system_prompt)
            generated_code = self._extract_code_from_response(response)
            
            # Log successful generation (without exposing content)
            self.generation_history.append({
                "timestamp": time.time(),
                "input_hash": input_hash,
                "success": True,
                "response_length": len(generated_code)
            })
            
            return generated_code
            
        except Exception as e:
            # Log failed generation
            self.generation_history.append({
                "timestamp": time.time(),
                "input_hash": input_hash,
                "success": False,
                "error_type": type(e).__name__
            })
            raise
    
    def _extract_code_from_response(self, response: str) -> str:
        """Extract Python code from LLM response"""
        # Look for code blocks
        code_pattern = r'```python\\n(.*?)\\n```'
        matches = re.findall(code_pattern, response, re.DOTALL)
        
        if matches:
            return matches[0].strip()
        
        # If no code blocks, try to find code-like content
        lines = response.split('\\n')
        code_lines = []
        in_code = False
        
        for line in lines:
            if any(keyword in line for keyword in ['import', 'def ', 'class ', 'gs.', 'scene.']):
                in_code = True
            if in_code:
                code_lines.append(line)
        
        if code_lines:
            return '\\n'.join(code_lines).strip()
        
        # Fallback: return the entire response
        return response.strip()
    
    def is_available(self) -> bool:
        """Check if the LLM interface is ready to use"""
        return self.provider.is_available()
    
    def get_provider_info(self) -> Dict[str, Any]:
        """Get information about the current LLM provider (sanitized)"""
        return {
            "provider": self.config.provider.value,
            "model": self.config.model,
            "available": self.provider.is_available(),
            "temperature": self.config.temperature,
            "api_key_configured": bool(self.config.api_key or 
                                     os.getenv("OPENAI_API_KEY") or 
                                     os.getenv("ANTHROPIC_API_KEY")),
            "total_requests": len(self.generation_history),
            "successful_requests": sum(1 for h in self.generation_history if h.get("success", False))
        }
    
    def get_security_report(self) -> Dict[str, Any]:
        """Get security report of LLM usage"""
        return {
            "total_requests": len(self.generation_history),
            "successful_requests": sum(1 for h in self.generation_history if h.get("success", False)),
            "rate_limit_hits": len(self.provider.request_history),
            "last_request_time": self.provider.last_request_time,
            "provider_type": self.config.provider.value,
            "security_features_enabled": True
        }