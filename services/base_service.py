"""
Base service class for all CVD assistance services.
Provides common functionality like error handling, Gemini API integration, and CVD-aware processing.
"""
import os
from typing import Optional, Dict, Any
from dotenv import load_dotenv
import time
from datetime import datetime

load_dotenv()

class BaseService:
    """Base class for all CVD assistance services"""
    
    def __init__(self):
        self.gemini_api_key = os.getenv("GEMINI_API_KEY", "")
        self.ai_available = bool(self.gemini_api_key)
        self.client = None
        self.model_name = "gemini-2.5-flash"  # Use newer model
        self._use_new_api = False
        
        if self.gemini_api_key:
            try:
                # Try new google.genai API first (better quota handling)
                from google import genai
                self.client = genai.Client(api_key=self.gemini_api_key)
                self._use_new_api = True
                print("✓ Using new google.genai API client")
            except ImportError:
                # Fallback to old API if new one not available
                try:
                    import google.generativeai as genai_old
                    genai_old.configure(api_key=self.gemini_api_key)
                    self.client = genai_old.GenerativeModel(self.model_name)
                    self._use_new_api = False
                    print("ℹ Using legacy google.generativeai API")
                except Exception as e:
                    print(f"Warning: Could not configure Gemini: {e}")
                    self.ai_available = False
                    self.client = None
            except Exception as e:
                print(f"Warning: Could not configure Gemini: {e}")
                self.ai_available = False
                self.client = None
        else:
            self.client = None
    
    def call_gemini(self, prompt: str, image=None, max_retries: int = 2) -> Dict[str, Any]:
        """
        Call Gemini API with error handling for quota/rate limits.
        
        Returns:
            {
                'success': bool,
                'text': str | None,
                'error': str | None,
                'ai_available': bool
            }
        """
        if not self.ai_available or not self.client:
            return {
                'success': False,
                'text': None,
                'error': 'AI service not available. Please check your API key.',
                'ai_available': False
            }
        
        for attempt in range(max_retries):
            try:
                # Use new API if available (better quota handling)
                if self._use_new_api:
                    # New google.genai API (from google import genai)
                    if image:
                        response = self.client.models.generate_content(
                            model=self.model_name,
                            contents=[image, prompt]
                        )
                    else:
                        response = self.client.models.generate_content(
                            model=self.model_name,
                            contents=prompt
                        )
                    text = response.text if hasattr(response, 'text') else str(response)
                else:
                    # Old google.generativeai API (fallback)
                    if image:
                        response = self.client.generate_content([image, prompt])
                    else:
                        response = self.client.generate_content(prompt)
                    text = response.text
                
                return {
                    'success': True,
                    'text': text,
                    'error': None,
                    'ai_available': True
                }
            
            except Exception as e:
                error_str = str(e).lower()
                
                # Check for quota/rate limit errors
                if '429' in error_str or 'quota' in error_str or 'rate limit' in error_str:
                    if attempt < max_retries - 1:
                        time.sleep(2 ** attempt)  # Exponential backoff
                        continue
                    
                    return {
                        'success': False,
                        'text': None,
                        'error': 'AI service quota exceeded. Please try again later.',
                        'ai_available': False
                    }
                else:
                    # Other errors
                    return {
                        'success': False,
                        'text': None,
                        'error': f'AI service error: {str(e)}',
                        'ai_available': True  # Service exists but had an error
                    }
        
        return {
            'success': False,
            'text': None,
            'error': 'AI service unavailable after retries.',
            'ai_available': False
        }
    
    def get_cvd_context(self, cvd_type: Optional[str]) -> str:
        """Get human-readable CVD type description"""
        cvd_types = {
            'protanopia': 'missing red cones (severe red deficiency)',
            'protanomaly': 'weak red cones (mild red deficiency)',
            'deuteranopia': 'missing green cones (severe green deficiency)',
            'deuteranomaly': 'weak green cones (mild green deficiency - most common)',
            'tritanopia': 'missing blue cones (severe blue deficiency)',
            'tritanomaly': 'weak blue cones (mild blue deficiency)',
            'normal': 'normal color vision'
        }
        return cvd_types.get(cvd_type or 'normal', 'normal color vision')

