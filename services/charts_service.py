"""
Charts Buddy Service - Analyzes charts and graphs for CVD users.
"""
import cv2
import numpy as np
import PIL.Image
from typing import Dict, Any, Optional
from .base_service import BaseService
import base64
import tempfile
import os

class ChartsService(BaseService):
    """Service for chart analysis for colorblind professionals, students, and artists"""
    
    def _generate_gtts_audio(self, text: str) -> Optional[dict]:
        """Generate audio from text using gTTS"""
        try:
            from gtts import gTTS
            import uuid
            
            if not text or len(text.strip()) == 0:
                return None
            
            # Create a unique filename
            audio_id = str(uuid.uuid4())[:8]
            audio_filename = f"chart_audio_{audio_id}.mp3"
            
            # Save to audio directory
            audio_dir = os.path.join(os.path.dirname(__file__), '..', 'data', 'audio')
            os.makedirs(audio_dir, exist_ok=True)
            audio_path = os.path.join(audio_dir, audio_filename)
            
            tts = gTTS(text, lang='en', slow=False)
            tts.save(audio_path)
            
            # Return URL instead of base64
            return {
                "mime": "audio/mpeg",
                "audio_url": f"/audio/{audio_filename}",
                "text": text
            }
        except Exception as e:
            print(f"❌ Error generating audio: {e}")
            return None
    
    def extract_colors(self, frame: np.ndarray) -> list:
        """Extract dominant colors from the chart"""
        try:
            # Reshape the image to be a list of pixels
            pixels = frame.reshape((-1, 3))
            pixels = np.float32(pixels)
            
            # Use k-means clustering to find dominant colors
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 0.2)
            k = 5  # Find top 5 colors
            _, labels, centers = cv2.kmeans(pixels, k, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
            
            # Convert to RGB and get hex codes
            colors = []
            for center in centers:
                rgb = center.astype(int)
                # Convert BGR to RGB
                rgb = [int(rgb[2]), int(rgb[1]), int(rgb[0])]
                hex_code = '#{:02x}{:02x}{:02x}'.format(rgb[0], rgb[1], rgb[2])
                colors.append({
                    'rgb': rgb,
                    'hex': hex_code,
                    'name': self.get_color_name(rgb)
                })
            
            return colors
        except Exception as e:
            print(f"Error extracting colors: {e}")
            return []
    
    def get_color_name(self, rgb: list) -> str:
        """Get approximate color name from RGB values"""
        r, g, b = rgb
        
        # Simple color categorization
        if r > 200 and g < 100 and b < 100:
            return "Red"
        elif r < 100 and g > 200 and b < 100:
            return "Green"
        elif r < 100 and g < 100 and b > 200:
            return "Blue"
        elif r > 200 and g > 200 and b < 100:
            return "Yellow"
        elif r > 200 and g < 100 and b > 200:
            return "Magenta"
        elif r < 100 and g > 200 and b > 200:
            return "Cyan"
        elif r > 200 and g > 150 and b < 100:
            return "Orange"
        elif r > 150 and g < 100 and b > 150:
            return "Purple"
        elif r < 100 and g < 100 and b < 100:
            return "Black/Dark Gray"
        elif r > 200 and g > 200 and b > 200:
            return "White/Light Gray"
        else:
            return "Gray/Neutral"
    
    def _generate_gtts_audio(self, text: str) -> Optional[dict]:
        """Generate audio from text using gTTS"""
        try:
            from gtts import gTTS
            import uuid
            
            if not text or len(text.strip()) == 0:
                return None
            
            # Create a unique filename
            audio_id = str(uuid.uuid4())[:8]
            audio_filename = f"chart_audio_{audio_id}.mp3"
            
            # Save to audio directory
            audio_dir = os.path.join(os.path.dirname(__file__), '..', 'data', 'audio')
            os.makedirs(audio_dir, exist_ok=True)
            audio_path = os.path.join(audio_dir, audio_filename)
            
            tts = gTTS(text, lang='en', slow=False)
            tts.save(audio_path)
            
            # Return URL instead of base64
            return {
                "mime": "audio/mpeg",
                "audio_url": f"/audio/{audio_filename}",
                "text": text
            }
        except Exception as e:
            print(f"❌ Error generating audio: {e}")
            return None
    
    def extract_colors(self, frame: np.ndarray) -> list:
        """Extract dominant colors from the chart"""
        try:
            # Reshape the image to be a list of pixels
            pixels = frame.reshape((-1, 3))
            pixels = np.float32(pixels)
            
            # Use k-means clustering to find dominant colors
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 0.2)
            k = 5  # Find top 5 colors
            _, labels, centers = cv2.kmeans(pixels, k, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
            
            # Convert to RGB and get hex codes
            colors = []
            for center in centers:
                rgb = center.astype(int)
                # Convert BGR to RGB
                rgb = [int(rgb[2]), int(rgb[1]), int(rgb[0])]
                hex_code = '#{:02x}{:02x}{:02x}'.format(rgb[0], rgb[1], rgb[2])
                colors.append({
                    'rgb': rgb,
                    'hex': hex_code,
                    'name': self.get_color_name(rgb)
                })
            
            return colors
        except Exception as e:
            print(f"Error extracting colors: {e}")
            return []
    
    def get_color_name(self, rgb: list) -> str:
        """Get approximate color name from RGB values"""
        r, g, b = rgb
        
        # Simple color categorization
        if r > 200 and g < 100 and b < 100:
            return "Red"
        elif r < 100 and g > 200 and b < 100:
            return "Green"
        elif r < 100 and g < 100 and b > 200:
            return "Blue"
        elif r > 200 and g > 200 and b < 100:
            return "Yellow"
        elif r > 200 and g < 100 and b > 200:
            return "Magenta"
        elif r < 100 and g > 200 and b > 200:
            return "Cyan"
        elif r > 200 and g > 150 and b < 100:
            return "Orange"
        elif r > 150 and g < 100 and b > 150:
            return "Purple"
        elif r < 100 and g < 100 and b < 100:
            return "Black/Dark Gray"
        elif r > 200 and g > 200 and b > 200:
            return "White/Light Gray"
        else:
            return "Gray/Neutral"
    
    def detect_chart_type(self, frame: np.ndarray) -> str:
        """Basic chart type detection using computer vision"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Detect vertical bars (bar chart)
        vertical_lines = cv2.HoughLinesP(gray, 1, np.pi/180, threshold=50, 
                                        minLineLength=50, maxLineGap=10)
        if vertical_lines is not None and len(vertical_lines) > 0:
            return "bar_chart"
        
        # Detect circles (pie chart)
        circles = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, 1, 20,
                                  param1=50, param2=30, minRadius=5, maxRadius=200)
        if circles is not None:
            return "pie_chart"
        
        return "unknown"
    
    def analyze_chart(self, frame: np.ndarray, cvd_type: Optional[str] = None) -> Dict[str, Any]:
        """
        Analyze chart/graph for colorblind users.
        
        Args:
            frame: OpenCV BGR image
            cvd_type: User's CVD type
        
        Returns:
            Analysis result dictionary
        """
        import time
        start_time = time.time()
        
        # Detect chart type
        chart_type = self.detect_chart_type(frame)
        
        # Extract dominant colors
        colors = self.extract_colors(frame)
        
        # Convert to PIL Image
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil_image = PIL.Image.fromarray(frame_rgb)
        
        # Build prompt
        cvd_context = self.get_cvd_context(cvd_type)
        
        # Create color description for context
        color_info = ", ".join([f"{c['name']} ({c['hex']})" for c in colors[:3]]) if colors else "various colors"
        
        # CVD-specific color guidance - only for problematic colors
        cvd_guidance = ""
        problematic_colors = []
        
        if cvd_type and cvd_type.lower() != 'normal':
            if cvd_type.lower() in ['protanopia', 'protanomaly', 'deuteranopia', 'deuteranomaly']:
                # Red-green CVD - check if chart has red or green colors
                problematic_colors = [c for c in colors if 'red' in c['name'].lower() or 'green' in c['name'].lower() or 'orange' in c['name'].lower() or 'brown' in c['name'].lower()]
                if problematic_colors:
                    cvd_guidance = "\n\nFor red/green/orange colors, describe by POSITION (top-right, left, etc.) instead of color name."
            elif cvd_type.lower() in ['tritanopia', 'tritanomaly']:
                # Blue-yellow CVD - check if chart has blue or yellow colors
                problematic_colors = [c for c in colors if 'blue' in c['name'].lower() or 'yellow' in c['name'].lower() or 'purple' in c['name'].lower()]
                if problematic_colors:
                    cvd_guidance = "\n\nFor blue/yellow colors, describe by POSITION instead of color name."
        
        prompt = f"""
You are a professional data analyst helping a colorblind person understand this chart/graph.

Provide a brief analysis in 2-3 sentences including:
1. Chart type and what it represents
2. List each color segment you see with its percentage value (e.g., "orange shows 10%, blue shows 30%")
3. Which segment has the highest/lowest value

Be specific - mention the COLOR NAME and the PERCENTAGE together for each segment.

Example: "This is a pie chart showing sales distribution. Orange shows 10%, green shows 7%, light blue shows 40%, dark blue shows 30%, and gray shows 13%. The light blue segment has the highest value at 40%."

MAXIMUM 3 sentences. Always pair color names with their percentages.
{cvd_guidance}
"""
        
        # Call Gemini
        ai_result = self.call_gemini(prompt, image=pil_image)
        
        # Extract chart type from AI response if available
        if ai_result['text']:
            ai_text_lower = ai_result['text'].lower()
            if 'pie chart' in ai_text_lower:
                chart_type = 'pie_chart'
            elif 'bar chart' in ai_text_lower or 'bar graph' in ai_text_lower:
                chart_type = 'bar_chart'
            elif 'line chart' in ai_text_lower or 'line graph' in ai_text_lower:
                chart_type = 'line_chart'
        
        # Generate audio summary
        audio_payload = None
        if ai_result['text'] and ai_result['text'] != 'AI analysis not available. Please review the chart manually.':
            # Create a concise audio summary
            audio_text = ai_result['text'][:500] + "..." if len(ai_result['text']) > 500 else ai_result['text']
            audio_payload = self._generate_gtts_audio(audio_text)
        
        processing_time = int((time.time() - start_time) * 1000)
        
        # Build response
        result = {
            'success': True,
            'ai_available': ai_result['ai_available'],
            'message': 'Chart analysis completed',
            'analysis': {
                'chart_type': chart_type,
                'ai_description': ai_result['text'] or 'AI analysis not available. Please review the chart manually.',
                'audio': audio_payload
            },
            'cvd_type_used': cvd_type,
            'timing': {
                'processing_ms': processing_time,
                'timestamp': int(time.time())
            },
            'errors': []
        }
        
        if ai_result['error']:
            result['errors'].append(ai_result['error'])
            result['message'] = 'Analysis completed with limited AI assistance'
        
        return result
    
    def save_to_firebase(self, username: str, result: Dict[str, Any]) -> bool:
        """Save chart analysis result to Firebase"""
        try:
            from services.firebase_service import FirebaseService
            firebase = FirebaseService()
            
            # Prepare data for storage (remove large binary data if any)
            storage_data = {
                'chart_type': result['analysis']['chart_type'],
                'ai_description': result['analysis']['ai_description'],
                'cvd_type_used': result.get('cvd_type_used'),
                'timestamp': result['timing']['timestamp']
            }
            
            return firebase.save_analysis_result(username, 'charts', storage_data)
        except Exception as e:
            print(f"Error saving to Firebase: {e}")
            return False

