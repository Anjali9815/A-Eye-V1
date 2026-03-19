"""
Traffic Signal Service - Detects traffic lights and signs for CVD drivers.
Uses position-based detection (not color) for maximum accessibility.
"""
import cv2
import numpy as np
import PIL.Image
from typing import Dict, Any, Optional, List
from .base_service import BaseService
import base64
import tempfile
import os

class TrafficService(BaseService):
    """Service for traffic signal and sign detection"""
    
    def _clean_text(self, text: str) -> str:
        """Remove asterisks and other markdown formatting from text"""
        if not text:
            return text
        text = text.replace('**', '').replace('*', '')
        text = text.replace('##', '').replace('#', '')
        return text.strip()
    
    def _generate_gtts_audio(self, text: str) -> Optional[dict]:
        """Generate audio from text using gTTS - returns audio URL instead of embedding the file"""
        try:
            from gtts import gTTS
            import uuid
            
            if not text or len(text.strip()) == 0:
                return None
            
            # Create a unique filename
            audio_id = str(uuid.uuid4())[:8]
            audio_filename = f"traffic_audio_{audio_id}.mp3"
            
            # Save to a temporary directory that the server can serve
            audio_dir = os.path.join(os.path.dirname(__file__), '..', 'data', 'audio')
            os.makedirs(audio_dir, exist_ok=True)
            audio_path = os.path.join(audio_dir, audio_filename)
            
            tts = gTTS(text, lang='en', slow=False)
            tts.save(audio_path)
            
            # Return URL instead of base64
            return {
                "mime": "audio/mpeg",
                "audio_url": f"/audio/{audio_filename}",
                "text": text  # Include text as fallback
            }
        except Exception as e:
            print(f"❌ Error generating audio: {e}")
            return None
    
    def detect_traffic_light_position(self, frame: np.ndarray) -> List[Dict[str, Any]]:
        """
        Detect traffic lights using POSITION and SHAPE, not color.
        This works for ALL colorblind types!
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        traffic_lights = []
        
        # Detect circular/rectangular shapes
        circles = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, 1, 20,
                                  param1=50, param2=30, minRadius=10, maxRadius=100)
        
        edges = cv2.Canny(gray, 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Check circles
        if circles is not None:
            circles = np.uint16(np.around(circles))
            for i in circles[0, :]:
                x, y, r = int(i[0]), int(i[1]), int(i[2])
                if y < frame.shape[0] * 0.6:  # Top 60% of frame
                    traffic_lights.append({
                        'center': (int(x), int(y)),
                        'radius': int(r),
                        'type': 'circular',
                        'position': 'top' if y < frame.shape[0] * 0.3 else 'middle'
                    })
        
        # Check rectangular contours
        for contour in contours:
            area = cv2.contourArea(contour)
            if 500 < area < 5000:
                x, y, w, h = cv2.boundingRect(contour)
                aspect_ratio = h / w if w > 0 else 0
                
                if 1.5 < aspect_ratio < 4.0 and y < frame.shape[0] * 0.6:
                    traffic_lights.append({
                        'center': (int(x + w//2), int(y + h//2)),
                        'bbox': (int(x), int(y), int(w), int(h)),
                        'type': 'rectangular',
                        'position': 'top' if y < frame.shape[0] * 0.3 else 'middle'
                    })
        
        return traffic_lights
    
    def determine_light_state_by_position(self, frame: np.ndarray, light_bbox: tuple) -> Optional[Dict[str, Any]]:
        """
        Determine which light is ON based on POSITION:
        - Top position = RED (STOP)
        - Middle position = YELLOW (CAUTION)
        - Bottom position = GREEN (GO)
        """
        if len(light_bbox) == 4:
            x, y, w, h = light_bbox
        else:
            center = light_bbox.get('center', (0, 0))
            x, y = center[0] - 20, center[1] - 60
            w, h = 40, 120
        
        roi = frame[max(0, y):min(frame.shape[0], y+h), max(0, x):min(frame.shape[1], x+w)]
        
        if roi.size == 0:
            return None
        
        # Divide into three sections
        h_third = h // 3
        top_section = roi[0:h_third, :]
        middle_section = roi[h_third:2*h_third, :]
        bottom_section = roi[2*h_third:, :]
        
        # Calculate brightness for each section
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        h_third = max(1, h // 3)
        
        brightnesses = [
            np.mean(gray[0:h_third]),
            np.mean(gray[h_third:2*h_third]),
            np.mean(gray[2*h_third:])
        ]
        
        max_idx = np.argmax(brightnesses)
        
        states = [
            {'state': 'RED', 'action': 'STOP - Do not proceed', 'position': 'TOP'},
            {'state': 'YELLOW', 'action': 'CAUTION - Prepare to stop', 'position': 'MIDDLE'},
            {'state': 'GREEN', 'action': 'GO - Proceed when clear', 'position': 'BOTTOM'}
        ]
        
        result = states[max_idx].copy()
        result['confidence'] = float(min(brightnesses[max_idx] / 255.0, 1.0))
        return result
    
    def detect_stop_sign(self, frame: np.ndarray) -> Optional[Dict[str, Any]]:
        """Detect stop signs using shape (octagon)"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for contour in contours:
            epsilon = 0.02 * cv2.arcLength(contour, True)
            approx = cv2.approxPolyDP(contour, epsilon, True)
            
            if len(approx) == 8:  # Octagon
                area = cv2.contourArea(contour)
                if 500 < area < 50000:
                    x, y, w, h = cv2.boundingRect(contour)
                    return {
                        'type': 'STOP SIGN',
                        'bbox': (int(x), int(y), int(w), int(h)),
                        'confidence': 0.8,
                        'action': 'STOP - Come to complete stop'
                    }
        return None
    
    def detect_yield_sign(self, frame: np.ndarray) -> Optional[Dict[str, Any]]:
        """Detect yield signs using triangular shape"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for contour in contours:
            epsilon = 0.02 * cv2.arcLength(contour, True)
            approx = cv2.approxPolyDP(contour, epsilon, True)
            
            if len(approx) == 3:  # Triangle
                area = cv2.contourArea(contour)
                if 500 < area < 50000:
                    x, y, w, h = cv2.boundingRect(contour)
                    return {
                        'type': 'YIELD SIGN',
                        'bbox': (int(x), int(y), int(w), int(h)),
                        'confidence': 0.7,
                        'action': 'YIELD - Slow down and give way'
                    }
        return None
    
    def detect_speed_limit_sign(self, frame: np.ndarray) -> Optional[Dict[str, Any]]:
        """Detect circular speed limit signs"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        circles = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, 1, 20,
                                  param1=50, param2=30, minRadius=15, maxRadius=100)
        
        if circles is not None:
            circles = np.uint16(np.around(circles))
            for i in circles[0, :]:
                x, y, r = int(i[0]), int(i[1]), int(i[2])
                if 20 < r < 80:
                    return {
                        'type': 'SPEED LIMIT SIGN',
                        'bbox': (int(x-r), int(y-r), int(2*r), int(2*r)),
                        'confidence': 0.6,
                        'action': 'Check speed limit sign'
                    }
        return None
    
    def analyze_traffic(self, frame: np.ndarray, cvd_type: Optional[str] = None) -> Dict[str, Any]:
        """
        Analyze traffic scene for colorblind drivers.
        
        Args:
            frame: OpenCV BGR image
            cvd_type: User's CVD type
        
        Returns:
            Analysis result dictionary
        """
        import time
        start_time = time.time()
        
        # Detect traffic lights
        lights = self.detect_traffic_light_position(frame)
        active_light = None
        
        for light in lights:
            if light['type'] == 'rectangular' and 'bbox' in light:
                bbox = tuple(int(x) for x in light['bbox'])
            else:
                center = light['center']
                r = light.get('radius', 20)
                bbox = (int(center[0] - r), int(center[1] - r), int(2*r), int(2*r))
            
            light_state = self.determine_light_state_by_position(frame, bbox)
            if light_state and light_state['confidence'] > 0.5:
                active_light = light_state
                break
        
        # Detect signs
        signs = []
        stop = self.detect_stop_sign(frame)
        if stop:
            signs.append(stop)
        
        yield_sign = self.detect_yield_sign(frame)
        if yield_sign:
            signs.append(yield_sign)
        
        speed = self.detect_speed_limit_sign(frame)
        if speed:
            signs.append(speed)
        
        # AI analysis
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil_image = PIL.Image.fromarray(frame_rgb)
        
        cvd_context = self.get_cvd_context(cvd_type)
        
        prompt = f"""
You are helping a driver with {cvd_context} navigate this traffic scene safely.

Give SHORT, NATURAL guidance like a friend in the passenger seat would. No bullet points, no asterisks, no formatting.

Instructions:
1. Start with the traffic light status using POSITION (top/middle/bottom light is on):
   - Top light on = Stop now
   - Middle light on = Slow down, get ready to stop
   - Bottom light on = You can go

2. Mention any important signs you see

3. Point out hazards: heavy traffic, pedestrians, blocked lanes, etc.

Keep it conversational and brief - 3-4 short sentences MAX. Talk like a human, not an AI.

Example good response:
"The top light is on at your intersection, so you need to stop. There's a Do Not Block Intersection sign overhead. Traffic looks pretty heavy up ahead, so be ready to stop even after the light changes."

Example bad response (too formal/formatted):
"**Traffic Lights:** * The overhead signal has the **top light active**, which means **STOP**."

Be helpful, natural, and concise.
"""
        
        ai_result = self.call_gemini(prompt, image=pil_image)
        
        # Clean the AI description text
        ai_text = ai_result['text'] or 'AI analysis not available. Please drive carefully.'
        ai_text = self._clean_text(ai_text)
        
        # Generate audio from the description for hands-free use
        audio_payload = None
        if ai_text and ai_text != 'AI analysis not available. Please drive carefully.':
            audio_payload = self._generate_gtts_audio(ai_text)
        
        processing_time = int((time.time() - start_time) * 1000)
        
        result = {
            'success': True,
            'ai_available': ai_result['ai_available'],
            'message': 'Traffic analysis completed',
            'analysis': {
                'traffic_light': active_light,
                'signs': signs,
                'ai_description': ai_text,
                'audio': audio_payload,
                'detection_method': 'position_based'
            },
            'timing': {
                'processing_time_ms': processing_time,
                'timestamp': int(time.time())
            }
        }
        
        return result
    
    def save_to_firebase(self, username: str, result: Dict[str, Any]) -> bool:
        """Save traffic analysis result to Firebase"""
        try:
            from services.firebase_service import FirebaseService
            firebase = FirebaseService()
            
            # Prepare data for storage (remove large binary data if any)
            storage_data = {
                'signal_positions': result['analysis'].get('signal_positions'),
                'ai_description': result['analysis'].get('ai_description'),
                'cvd_type_used': result.get('cvd_type_used'),
                'timestamp': result['timing']['timestamp']
            }
            
            return firebase.save_analysis_result(username, 'traffic', storage_data)
        except Exception as e:
            print(f"Error saving to Firebase: {e}")
            return False
