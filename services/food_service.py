"""
Food Buddy Service - Analyzes food freshness and safety for CVD users.
Uses texture and pattern analysis instead of color.
Supports multiple input modes: image, video, camera, realtime.
"""
import cv2
import numpy as np
import PIL.Image
from typing import Dict, Any, Optional, List
from .base_service import BaseService
import time
import base64
import tempfile
import os

class FoodService(BaseService):
    """Service for food analysis using non-color cues"""
    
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
    
    def calc_color_ratio_hsv(self, frame_bgr: np.ndarray, lower: tuple, upper: tuple) -> float:
        """Calculate ratio of pixels in HSV range"""
        hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, np.array(lower, dtype=np.uint8), np.array(upper, dtype=np.uint8))
        return float(np.count_nonzero(mask)) / float(mask.size) if mask.size > 0 else 0.0
    
    def assess_freshness_texture(self, frame_bgr: np.ndarray) -> Dict[str, Any]:
        """Analyze texture patterns that indicate freshness/spoilage"""
        gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
        
        # Detect smoothness (fresh food) vs roughness (spoiled)
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        texture_variance = laplacian.var()
        
        # Detect edges (wrinkles, spots indicate aging)
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.count_nonzero(edges) / edges.size
        
        return {
            'smoothness': texture_variance,
            'edge_density': edge_density,
            'is_fresh': texture_variance > 100 and edge_density < 0.15
        }
    
    def assess_banana_advanced(self, frame_bgr: np.ndarray) -> str:
        """Advanced banana ripeness assessment"""
        green = self.calc_color_ratio_hsv(frame_bgr, (35, 40, 40), (85, 255, 255))
        yellow = self.calc_color_ratio_hsv(frame_bgr, (20, 80, 80), (35, 255, 255))
        brown = self.calc_color_ratio_hsv(frame_bgr, (5, 50, 20), (20, 255, 120))
        
        texture = self.assess_freshness_texture(frame_bgr)
        
        if brown > 0.15:
            return "OVERRIPE: Brown spots detected. Best for smoothies or banana bread. Avoid if mushy."
        elif yellow > 0.20 and green < 0.10:
            return "RIPE: Yellow appearance, good to eat now. Perfect ripeness."
        elif green > 0.15:
            return "UNDERRIPE: Green appearance, needs 2-3 days to ripen. Will be firmer."
        else:
            return "RIPE: Yellow appearance detected. Ready to consume."
    
    def assess_tomato_advanced(self, frame_bgr: np.ndarray) -> str:
        """Advanced tomato ripeness assessment"""
        red = max(
            self.calc_color_ratio_hsv(frame_bgr, (0, 80, 80), (10, 255, 255)),
            self.calc_color_ratio_hsv(frame_bgr, (170, 80, 80), (180, 255, 255))
        )
        green = self.calc_color_ratio_hsv(frame_bgr, (35, 40, 40), (85, 255, 255))
        
        if red > 0.20:
            return "RIPE: Red appearance suggests ripeness. Should yield slightly to gentle pressure."
        elif green > 0.15:
            return "UNDERRIPE: Green appearance indicates unripe. Will be firm and less flavorful."
        else:
            return "Check firmness: Ripe tomatoes should be slightly soft, not hard."
    
    def assess_meat_advanced(self, frame_bgr: np.ndarray) -> str:
        """Advanced meat freshness and doneness assessment"""
        red = max(
            self.calc_color_ratio_hsv(frame_bgr, (0, 60, 60), (10, 255, 255)),
            self.calc_color_ratio_hsv(frame_bgr, (170, 60, 60), (180, 255, 255))
        )
        brown = self.calc_color_ratio_hsv(frame_bgr, (5, 50, 20), (25, 200, 160))
        gray = self.calc_color_ratio_hsv(frame_bgr, (0, 0, 0), (180, 40, 120))
        
        if gray > 0.15:
            return "SPOILED: Gray appearance indicates spoilage. DO NOT CONSUME. Check smell and discard if foul."
        elif brown > 0.20:
            return "COOKED: Brown appearance suggests well-cooked. Safe internal temperature should be 145-165°F."
        elif red > 0.15:
            return "RAW/UNDERCOOKED: Red/pink appearance. Cook to safe temperature (165°F chicken, 145°F beef)."
        else:
            return "Check texture and smell: Fresh meat should not be slimy or have foul odor."
    
    def assess_produce_advanced(self, frame_bgr: np.ndarray, item_type: str) -> str:
        """Advanced produce assessment"""
        if item_type == "banana":
            return self.assess_banana_advanced(frame_bgr)
        elif item_type == "tomato":
            return self.assess_tomato_advanced(frame_bgr)
        elif item_type == "meat":
            return self.assess_meat_advanced(frame_bgr)
        else:
            texture = self.assess_freshness_texture(frame_bgr)
            if texture['is_fresh']:
                return "Appears fresh based on texture analysis. Check for firmness and smell."
            else:
                return "Texture suggests possible aging. Inspect carefully before consuming."
    
    def analyze_frame_food(self, frame: np.ndarray, item_type: str = "generic", cvd_type: Optional[str] = None) -> Dict[str, Any]:
        """
        Analyze a single food frame.
        
        Args:
            frame: OpenCV BGR image
            item_type: Type of food (banana, tomato, meat, generic)
            cvd_type: User's CVD type
        
        Returns:
            Analysis result dictionary for single frame
        """
        # Rule-based assessment
        assessment = self.assess_produce_advanced(frame, item_type)
        
        # Determine safety status
        assessment_lower = assessment.lower()
        if "spoiled" in assessment_lower or "discard" in assessment_lower or "do not consume" in assessment_lower:
            safety_status = "unsafe"
        elif "undercooked" in assessment_lower or "raw" in assessment_lower:
            safety_status = "needs_cooking"
        elif "ripe" in assessment_lower or "fresh" in assessment_lower:
            safety_status = "safe"
        else:
            safety_status = "check_manually"
        
        # AI analysis
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil_image = PIL.Image.fromarray(frame_rgb)
        
        cvd_context = self.get_cvd_context(cvd_type)
        
        prompt = f"""
        You are assisting a person with {cvd_context} in analyzing food.
        
        Analyze this food image focusing on NON-COLOR cues:
        1. Texture and surface patterns (smooth, wrinkled, spotted)
        2. Shape and structure
        3. Visual patterns that indicate freshness/spoilage
        4. Cooking doneness indicators (for meat)
        5. Safety concerns
        
        Provide:
        - Classification: FRESH/SAFE, UNDERRIPE, RIPE, OVERRIPE, SPOILED, UNDERCOOKED, WELL-COOKED
        - Specific visual cues you observe (without mentioning colors)
        - Safety recommendation: SAFE TO EAT, COOK MORE, DISCARD
        - Practical advice for shopping or cooking
        
        Item type: {item_type}
        Be concise but specific (2-3 sentences).
        """
        
        ai_result = self.call_gemini(prompt, image=pil_image)
        
        # Clean the AI analysis text
        ai_text = ai_result['text'] or 'AI analysis not available'
        ai_text = self._clean_text(ai_text)
        
        return {
            'item_type': item_type,
            'assessment': assessment,
            'ai_analysis': ai_text,
            'safety_status': safety_status,
            'ai_available': ai_result['ai_available']
        }
    
    def analyze_food(self, frame: np.ndarray, item_type: str = "generic", cvd_type: Optional[str] = None, mode: str = 'image') -> Dict[str, Any]:
        """
        Analyze food freshness and safety with multi-mode support.
        
        Args:
            frame: OpenCV BGR image
            item_type: Type of food (banana, tomato, meat, generic)
            cvd_type: User's CVD type
            mode: Analysis mode (image, video, camera, realtime)
        
        Returns:
            Analysis result dictionary
        """
        start_time = time.time()
        
        # Single frame analysis
        frame_result = self.analyze_frame_food(frame, item_type, cvd_type)
        
        processing_time = int((time.time() - start_time) * 1000)
        
        # Generate audio from AI analysis or assessment
        audio_payload = None
        audio_text = frame_result['ai_analysis'] if frame_result['ai_analysis'] else frame_result['assessment']
        if audio_text:
            audio_payload = self._generate_gtts_audio(audio_text)
        
        result = {
            'success': True,
            'ai_available': frame_result['ai_available'],
            'message': 'Food analysis completed',
            'analysis': {
                'item_type': item_type,
                'rule_based_assessment': frame_result['assessment'],
                'ai_analysis': frame_result['ai_analysis'],
                'safety_status': frame_result['safety_status'],
                'audio': audio_payload
            },
            'cvd_type_used': cvd_type,
            'timing': {
                'processing_ms': processing_time
            },
            'errors': []
        }
        
        return result
    
    def save_to_firebase(self, username: str, result: Dict[str, Any]) -> bool:
        """Save food analysis result to Firebase"""
        try:
            from services.firebase_service import FirebaseService
            firebase = FirebaseService()
            
            # Prepare data for storage (remove large binary data if any)
            storage_data = {
                'item_type': result['analysis'].get('item_type'),
                'safety_status': result['analysis'].get('safety_status'),
                'rule_based_assessment': result['analysis'].get('rule_based_assessment'),
                'ai_description': result['analysis'].get('ai_description'),
                'cvd_type_used': result.get('cvd_type_used'),
                'timestamp': result['timing'].get('processing_ms')
            }
            
            return firebase.save_analysis_result(username, 'food', storage_data)
        except Exception as e:
            print(f"Error saving to Firebase: {e}")
            return False
    
    def analyze_video(self, video_path: str, item_type: str = "generic", cvd_type: Optional[str] = None, 
                     max_samples: int = 5, sample_every_n_frames: int = 30) -> Dict[str, Any]:
        """
        Analyze video by sampling frames.
        
        Args:
            video_path: Path to video file
            item_type: Type of food
            cvd_type: User's CVD type
            max_samples: Maximum frames to analyze
            sample_every_n_frames: Sample every N frames
        
        Returns:
            Analysis with samples
        """
        start_time = time.time()
        
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise ValueError("Could not open video file")
            
            samples = []
            frame_count = 0
            sample_count = 0
            
            while sample_count < max_samples and cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                
                if frame_count % sample_every_n_frames == 0:
                    frame_analysis = self.analyze_frame_food(frame, item_type, cvd_type)
                    samples.append({
                        'index': sample_count,
                        'frame_number': frame_count,
                        **frame_analysis
                    })
                    sample_count += 1
                
                frame_count += 1
            
            cap.release()
            
            processing_time = int((time.time() - start_time) * 1000)
            
            return {
                'success': True,
                'ai_available': True,
                'message': f'Analyzed {sample_count} samples from video',
                'analysis': {
                    'item_type': item_type,
                    'samples': samples,
                    'total_frames_processed': frame_count
                },
                'cvd_type_used': cvd_type,
                'timing': {
                    'processing_ms': processing_time
                },
                'errors': []
            }
        
        except Exception as e:
            return {
                'success': False,
                'ai_available': False,
                'message': 'Video analysis failed',
                'analysis': {},
                'cvd_type_used': cvd_type,
                'timing': {'processing_ms': int((time.time() - start_time) * 1000)},
                'errors': [str(e)]
            }
    
    def analyze_realtime(self, video_path: str, item_type: str = "generic", cvd_type: Optional[str] = None,
                        duration_seconds: float = 10, interval_seconds: float = 5) -> Dict[str, Any]:
        """
        Analyze realtime video capture with timed intervals.
        
        Args:
            video_path: Path to video file
            item_type: Type of food
            cvd_type: User's CVD type
            duration_seconds: How long to capture
            interval_seconds: Time between snapshots
        
        Returns:
            Analysis with snapshots
        """
        start_time = time.time()
        
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise ValueError("Could not open video file")
            
            fps = cap.get(cv2.CAP_PROP_FPS) or 30
            interval_frames = int(fps * interval_seconds)
            duration_frames = int(fps * duration_seconds)
            
            snapshots = []
            frame_count = 0
            snapshot_count = 0
            
            while frame_count < duration_frames and cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                
                if frame_count % interval_frames == 0:
                    frame_analysis = self.analyze_frame_food(frame, item_type, cvd_type)
                    snapshots.append({
                        'timestamp_index': snapshot_count,
                        'frame_number': frame_count,
                        'timestamp_seconds': round((frame_count / fps) if fps else 0, 2),
                        **frame_analysis
                    })
                    snapshot_count += 1
                
                frame_count += 1
            
            cap.release()
            
            processing_time = int((time.time() - start_time) * 1000)
            
            return {
                'success': True,
                'ai_available': True,
                'message': f'Captured {snapshot_count} snapshots over {duration_seconds}s',
                'analysis': {
                    'item_type': item_type,
                    'snapshots': snapshots,
                    'total_frames_processed': frame_count,
                    'duration_seconds': duration_seconds
                },
                'cvd_type_used': cvd_type,
                'timing': {
                    'processing_ms': processing_time
                },
                'errors': []
            }
        
        except Exception as e:
            return {
                'success': False,
                'ai_available': False,
                'message': 'Realtime analysis failed',
                'analysis': {},
                'cvd_type_used': cvd_type,
                'timing': {'processing_ms': int((time.time() - start_time) * 1000)},
                'errors': [str(e)]
            }

