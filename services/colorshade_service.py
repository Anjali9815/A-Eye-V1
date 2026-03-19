"""
Color Shade Service - Identifies colors and provides CVD simulations.
"""
import cv2
import numpy as np
import PIL.Image
from typing import Dict, Any, Optional, List
from .base_service import BaseService
import base64
import tempfile
import os

class ColorShadeService(BaseService):
    """Service for color detection and CVD simulation"""
    
    def _clean_text(self, text: str) -> str:
        """Remove asterisks and other markdown formatting from text"""
        if not text:
            return text
        # Remove asterisks used for bold/italic
        text = text.replace('**', '').replace('*', '')
        # Remove other common markdown symbols if needed
        text = text.replace('##', '').replace('#', '')
        return text.strip()
    
    def _generate_gtts_audio(self, text: str) -> Optional[dict]:
        """
        Generate audio from text using gTTS (Google Text-to-Speech).
        Returns dict with mime, audio_base64, and data_url.
        """
        try:
            from gtts import gTTS
            
            if not text or len(text.strip()) == 0:
                return None
            
            with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
                tmp_path = tmp.name
            
            tts = gTTS(text, lang='en', slow=False)
            tts.save(tmp_path)
            
            with open(tmp_path, 'rb') as f:
                audio_b64 = base64.b64encode(f.read()).decode("utf-8")
            
            os.remove(tmp_path)
            
            return {
                "mime": "audio/mpeg",
                "audio_base64": audio_b64,
                "data_url": f"data:audio/mpeg;base64,{audio_b64}",
            }
        except Exception as e:
            print(f"❌ Error generating audio: {e}")
            return None
    
    COLOR_DICTIONARY = {
        'red': ([0, 50, 50], [10, 255, 255], (0, 0, 255)),
        'orange': ([10, 50, 50], [25, 255, 255], (0, 165, 255)),
        'yellow': ([20, 50, 50], [35, 255, 255], (0, 255, 255)),
        'green': ([50, 50, 50], [80, 255, 255], (0, 255, 0)),
        'blue': ([100, 50, 50], [130, 255, 255], (255, 0, 0)),
        'purple': ([130, 50, 50], [160, 255, 255], (128, 0, 128)),
        'pink': ([140, 30, 50], [170, 255, 255], (203, 192, 255)),
        'brown': ([10, 50, 20], [30, 255, 100], (42, 42, 165)),
        'black': ([0, 0, 0], [180, 255, 50], (0, 0, 0)),
        'white': ([0, 0, 200], [180, 30, 255], (255, 255, 255)),
        'gray': ([0, 0, 100], [180, 30, 200], (128, 128, 128)),
    }
    
    def rgb_to_color_name(self, r: int, g: int, b: int) -> str:
        """Convert RGB to color name using the dictionary"""
        hsv = cv2.cvtColor(np.uint8([[[b, g, r]]]), cv2.COLOR_BGR2HSV)[0][0]
        h, s, v = hsv
        
        for color_name, (lower, upper, _) in self.COLOR_DICTIONARY.items():
            if lower[0] <= h <= upper[0] and lower[1] <= s <= upper[1] and lower[2] <= v <= upper[2]:
                return color_name
        
        return 'unknown'
    
    def get_detailed_color_name(self, r: int, g: int, b: int) -> str:
        """Get specific color name based on RGB values"""
        # Check for grayscale colors first
        if max(r, g, b) - min(r, g, b) < 30:
            brightness = (r + g + b) / 3
            if brightness < 50:
                return "black"
            elif brightness < 100:
                return "dark gray"
            elif brightness < 150:
                return "gray"
            elif brightness < 200:
                return "light gray"
            else:
                return "white"
        
        # Determine dominant color based on RGB values
        if r > g and r > b:
            # Red dominant
            if g > 150 and b < 100:
                return "orange" if g < 200 else "yellow"
            elif g > 100 and b > 100:
                return "pink"
            elif b > 150:
                return "magenta"
            else:
                return "red"
        elif g > r and g > b:
            # Green dominant
            if r > 150:
                return "yellow"
            elif b > 100:
                return "cyan" if b > 150 else "teal"
            else:
                return "green"
        elif b > r and b > g:
            # Blue dominant
            if r > 150:
                return "magenta"
            elif g > 150:
                return "cyan"
            elif r > 100 and g < 100:
                return "purple"
            else:
                return "blue"
        
        # Fallback to base color name
        return self.rgb_to_color_name(r, g, b)
    
    def detect_dominant_colors(self, frame: np.ndarray, k: int = 10) -> List[Dict[str, Any]]:
        """Detect dominant colors in an image using K-means clustering"""
        data = np.float32(frame.reshape(-1, 3))
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
        _, labels, centers = cv2.kmeans(data, k, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
        
        unique, counts = np.unique(labels, return_counts=True)
        sorted_indices = np.argsort(counts)[::-1]
        
        colors_with_names = []
        seen_colors = set()
        
        for idx in sorted_indices:
            b, g, r = centers[unique[idx]].astype(int)
            rounded_color = (round(b/20)*20, round(g/20)*20, round(r/20)*20)
            color_name = self.rgb_to_color_name(r, g, b)
            percentage = (counts[idx] / len(labels)) * 100
            
            if (rounded_color not in seen_colors) or (percentage > 5):
                seen_colors.add(rounded_color)
                shade_name = self.get_detailed_color_name(r, g, b)
                
                colors_with_names.append({
                    'color': (int(b), int(g), int(r)),
                    'rgb': (int(r), int(g), int(b)),
                    'name': shade_name,
                    'percentage': percentage
                })
        
        return colors_with_names
    
    def colorblind_simulation(self, frame: np.ndarray, cvd_type: str = 'protanopia') -> np.ndarray:
        """
        Simulate colorblindness to show what colorblind people see.
        
        Types:
        - 'protanopia': Missing red cones (severe red deficiency)
        - 'protanomaly': Weak red cones (mild red deficiency)
        - 'deuteranopia': Missing green cones (severe green deficiency)
        - 'deuteranomaly': Weak green cones (mild green deficiency - most common)
        - 'tritanopia': Missing blue cones (severe blue deficiency)
        - 'tritanomaly': Weak blue cones (mild blue deficiency)
        """
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        transforms = {
            'protanopia': np.array([
                [0.56667, 0.43333, 0.00000],
                [0.55833, 0.44167, 0.00000],
                [0.00000, 0.24167, 0.75833]
            ]),
            'protanomaly': np.array([
                [0.81700, 0.18300, 0.00000],
                [0.33300, 0.66700, 0.00000],
                [0.00000, 0.12500, 0.87500]
            ]),
            'deuteranopia': np.array([
                [0.62500, 0.37500, 0.00000],
                [0.70000, 0.30000, 0.00000],
                [0.00000, 0.30000, 0.70000]
            ]),
            'deuteranomaly': np.array([
                [0.80000, 0.20000, 0.00000],
                [0.25833, 0.74167, 0.00000],
                [0.00000, 0.14167, 0.85833]
            ]),
            'tritanopia': np.array([
                [0.95047, 0.00000, 0.00000],
                [0.00000, 1.00000, 0.00000],
                [0.00000, 0.00000, 1.00000]
            ]),
            'tritanomaly': np.array([
                [0.96700, 0.03300, 0.00000],
                [0.00000, 0.73300, 0.26700],
                [0.00000, 0.18300, 0.81700]
            ])
        }
        
        transform = transforms.get(cvd_type)
        if transform is None:
            return frame
        
        shape = rgb.shape
        flat = rgb.reshape(-1, 3)
        converted = flat @ transform.T
        converted = np.clip(converted, 0, 255).astype(np.uint8)
        result = converted.reshape(shape)
        
        return cv2.cvtColor(result, cv2.COLOR_RGB2BGR)
    
    def analyze_colors(self, frame: np.ndarray, cvd_type: Optional[str] = None) -> Dict[str, Any]:
        """
        Analyze colors in image for colorblind users.
        
        Args:
            frame: OpenCV BGR image
            cvd_type: User's CVD type
        
        Returns:
            Analysis result dictionary
        """
        import time
        start_time = time.time()
        
        # Detect dominant colors
        colors_info = self.detect_dominant_colors(frame, k=10)
        
        # AI description
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil_image = PIL.Image.fromarray(frame_rgb)
        
        color_list = ", ".join([f"{c['name']} ({c['percentage']:.1f}%)" for c in colors_info[:3]])
        
        prompt = f"""
        You are a helpful Color Assistant for people who may have difficulty identifying colors.
        
        Describe the colors in this image in a clear, detailed way:
        1. Identify the main item (shirt, dress, object, etc.)
        2. Describe its primary color and shade (e.g., "bright pink", "navy blue", "forest green", "pale yellow")
        3. If there are secondary colors, patterns, or text, describe them
        4. Be specific about the shade - use descriptive terms like "bright", "dark", "pale", "vivid", "muted"
        
        Detected colors: {color_list}
        
        Format your response like:
        "The [item] is [shade + color]. [Additional details about patterns, text, or secondary colors if present]."
        
        Examples:
        - "The t-shirt is bright pink with white text and logo."
        - "The dress is deep navy blue with small yellow polka dots."
        - "The sweater is forest green with dark brown stripes."
        - "The shirt is pale lavender with no patterns."
        
        Keep it natural and conversational. Help them understand exactly what colors they're looking at.
        """
        
        ai_result = self.call_gemini(prompt, image=pil_image)
        
        # Clean the AI description text
        ai_text = ai_result['text'] or 'AI description not available.'
        ai_text = self._clean_text(ai_text)
        
        # Generate audio from the description
        audio_payload = None
        if ai_text and ai_text != 'AI description not available.':
            # Use only the AI description for audio
            audio_payload = self._generate_gtts_audio(ai_text)
        
        processing_time = int((time.time() - start_time) * 1000)
        
        result = {
            'success': True,
            'ai_available': ai_result['ai_available'],
            'message': 'Color analysis completed',
            'analysis': {
                'colors': [
                    {
                        'name': c['name'],
                        'rgb': tuple(int(x) for x in c['rgb']),  # Convert numpy types to Python ints
                        'bgr': tuple(int(x) for x in c['color']),  # Convert numpy types to Python ints
                        'percentage': float(round(c['percentage'], 2))  # Ensure float, not numpy float
                    }
                    for c in colors_info[:5]
                ],
                'ai_description': ai_text,
                'audio': audio_payload
            },
            'cvd_type_used': cvd_type,
            'timing': {
                'processing_ms': processing_time
            },
            'errors': []
        }
        
        if ai_result['error']:
            result['errors'].append(ai_result['error'])
            result['message'] = 'Analysis completed with limited AI assistance'
        
        return result
    
    def save_to_firebase(self, username: str, result: Dict[str, Any]) -> bool:
        """Save colorshade analysis result to Firebase"""
        try:
            from services.firebase_service import FirebaseService
            firebase = FirebaseService()
            
            # Prepare data for storage - use actual result structure
            storage_data = {
                'colors': result['analysis'].get('colors', []),
                'ai_description': result['analysis'].get('ai_description'),
                'cvd_type_used': result.get('cvd_type_used'),
                'processing_ms': result['timing'].get('processing_ms')
            }
            
            return firebase.save_analysis_result(username, 'colorshade', storage_data)
        except Exception as e:
            print(f"Error saving to Firebase: {e}")
            return False
    
    def simulate_colorblind(self, frame: np.ndarray, cvd_type: str = 'protanopia') -> np.ndarray:
        """Simulate colorblind view of image"""
        return self.colorblind_simulation(frame, cvd_type)

