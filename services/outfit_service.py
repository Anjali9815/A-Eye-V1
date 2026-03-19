"""
Outfit Buddy Service - Analyzes outfits with weather context for CVD users.
Now includes voice output generated using gTTS (Google Text-to-Speech).
"""
import os
import time
import base64
import tempfile
from typing import Dict, Any, Optional

import cv2
import numpy as np
import PIL.Image
import requests
from gtts import gTTS

from .base_service import BaseService


def _sanitize_city(raw: Optional[str], fallback: str) -> str:
    """Ensure 'string', 'none', or blank values are treated as no city."""
    if not raw:
        return fallback
    s = raw.strip()
    if s.lower() in ("string", "none", "null", ""):
        return fallback
    return s


class OutfitService(BaseService):
    """Service for outfit analysis with weather + voice feedback (gTTS)."""

    def __init__(self):
        super().__init__()
        self.weather_api_key = os.getenv("WEATHER_API_KEY", "")
        self.default_city = os.getenv("CITY", "New York")

    def _clean_text(self, text: str) -> str:
        """Remove asterisks and other markdown formatting from text"""
        if not text:
            return text
        # Remove asterisks used for bold/italic
        text = text.replace('**', '').replace('*', '')
        # Remove other common markdown symbols if needed
        text = text.replace('##', '').replace('#', '')
        return text.strip()

    # ---------- Weather ----------

    def get_weather(self, city: Optional[str] = None) -> Dict[str, Any]:
        city = _sanitize_city(city, self.default_city)

        if not self.weather_api_key:
            return {
                "success": False,
                "temperature": None,
                "description": "Weather service not available",
                "city": city,
                "error": "WEATHER_API_KEY not configured",
            }

        try:
            url = (
                "http://api.openweathermap.org/data/2.5/weather"
                f"?q={city}&appid={self.weather_api_key}&units=metric"
            )
            resp = requests.get(url, timeout=5)
            resp.raise_for_status()
            data = resp.json()
            temp = data["main"]["temp"]
            desc = data["weather"][0]["description"]

            return {
                "success": True,
                "temperature": temp,
                "description": desc,
                "city": city,
                "error": None,
            }
        except Exception as e:
            return {
                "success": False,
                "temperature": None,
                "description": "Unable to fetch weather",
                "city": city,
                "error": str(e),
            }

    # ---------- Dominant Color ----------

    def extract_major_color(self, frame: np.ndarray) -> tuple:
        pixels = np.float32(frame.reshape(-1, 3))
        n_colors = 3
        criteria = (
            cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER,
            200,
            0.1,
        )
        _, labels, palette = cv2.kmeans(
            pixels,
            n_colors,
            None,
            criteria,
            10,
            cv2.KMEANS_RANDOM_CENTERS,
        )
        _, counts = np.unique(labels, return_counts=True)
        dominant = palette[np.argmax(counts)].astype(int)
        color_tuple = tuple(int(x) for x in dominant)
        print(f"Detected dominant color (BGR): {color_tuple}")
        return color_tuple

    # ---------- gTTS Voice Generation ----------

    def _generate_gtts_audio(self, text: str) -> Optional[dict]:
        """
        Generate speech using Google Text-to-Speech (gTTS).
        Returns dict with mime, audio_base64, and data_url.
        """
        try:
            if not text or not text.strip():
                return None

            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
                mp3_path = tmp.name

            tts = gTTS(text=text, lang="en")
            tts.save(mp3_path)

            with open(mp3_path, "rb") as f:
                audio_b64 = base64.b64encode(f.read()).decode("utf-8")

            return {
                "mime": "audio/mpeg",
                "audio_base64": audio_b64,
                "data_url": f"data:audio/mpeg;base64,{audio_b64}",
                "filename": os.path.basename(mp3_path),
            }
        except Exception as e:
            print(f"gTTS generation failed: {e}")
            return None

    # ---------- Outfit Analysis ----------

    def analyze_outfit(
        self,
        frame: np.ndarray,
        city: Optional[str] = None,
        cvd_type: Optional[str] = None,
        speak: bool = True,  # Default: generate audio
    ) -> Dict[str, Any]:
        start_time = time.time()

        # 1️⃣ Weather
        weather = self.get_weather(city)
        temp = weather.get("temperature")
        weather_desc = weather.get("description")

        # 2️⃣ Dominant Color
        dominant_color_bgr = self.extract_major_color(frame)

        # 3️⃣ Convert to RGB for Gemini
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil_image = PIL.Image.fromarray(frame_rgb)

        # 4️⃣ AI Prompt with CVD-aware instructions
        if weather.get("success") and temp is not None:
            weather_line = f"Today's weather: '{weather_desc}', {temp}°C."
        else:
            weather_line = "Today's weather: information not available."

        # Build CVD-aware prompt if CVD type is provided
        cvd_instruction = ""
        if cvd_type:
            cvd_instruction = f"""
IMPORTANT: The user has {cvd_type} color blindness. 
When describing colors, provide context clues (patterns, positions, descriptions) beyond just color names.
For example, instead of just saying "red shirt", say "the darker/burgundy colored shirt (left side, darker shade)".
Help them understand colors through non-color descriptors, patterns, and brightness when possible.
Suggest outfit choices that work well for their color vision type.
            """

        prompt = f"""
        You are an Outfit Advisor. Be brief and clear.
        
        {weather_line}
        {cvd_instruction}
        
        Format your response in 2-3 sentences:
        1. First sentence: Describe what the person is wearing (colors and clothing type)
        2. Second sentence: Given the weather, briefly say if it's appropriate OR what they should add/change
        
        Example: "You're wearing a dark blue sweater and jeans. For today's cold weather at 5°C, add a warm jacket and scarf."
        
        Keep it short and practical.
        """

        ai_result = self.call_gemini(prompt, image=pil_image)
        processing_time = int((time.time() - start_time) * 1000)

        description_text = (
            ai_result.get("text")
            or "AI analysis not available. Please check your outfit manually."
        )
        
        # Clean the description text from markdown formatting
        description_text = self._clean_text(description_text)

        # 5️⃣ Build response
        result: Dict[str, Any] = {
            "success": True,
            "ai_available": ai_result.get("ai_available", False),
            "message": "Outfit analysis completed",
            "analysis": {
                "outfit_description": description_text,
                "dominant_color_bgr": dominant_color_bgr,
                "weather": {
                    "city": weather.get("city", _sanitize_city(city, self.default_city)),
                    "temperature": float(temp) if temp is not None else None,
                    "description": weather_desc or "Weather unavailable",
                    "available": weather.get("success", False),
                },
            },
            "cvd_type_used": cvd_type,
            "timing": {"processing_ms": processing_time},
            "errors": [],
        }

        # 6️⃣ Add gTTS audio
        if speak:
            audio_payload = self._generate_gtts_audio(description_text)
            if audio_payload:
                result["analysis"]["audio"] = audio_payload
            else:
                result["errors"].append("gTTS audio generation failed")

        # 7️⃣ Handle errors
        if ai_result.get("error"):
            result["errors"].append(ai_result["error"])
            result["message"] = "Analysis completed with limited AI assistance"

        if not weather.get("success"):
            result["errors"].append(
                f"Weather unavailable: {weather.get('error', 'Unknown error')}"
            )

        return result
    
    def save_to_firebase(self, username: str, result: Dict[str, Any]) -> bool:
        """Save outfit analysis result to Firebase"""
        try:
            from services.firebase_service import FirebaseService
            firebase = FirebaseService()
            
            # Prepare data for storage (remove large binary data if any)
            storage_data = {
                'outfit_type': result['analysis'].get('outfit_type'),
                'color_combinations': result['analysis'].get('color_combinations'),
                'ai_description': result['analysis'].get('ai_description'),
                'cvd_type_used': result.get('cvd_type_used'),
                'timestamp': result['timing'].get('timestamp')
            }
            
            return firebase.save_analysis_result(username, 'outfit', storage_data)
        except Exception as e:
            print(f"Error saving to Firebase: {e}")
            return False
