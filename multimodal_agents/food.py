import cv2
import numpy as np
import os
import PIL.Image
import threading
import pyttsx3
import google.generativeai as genai
from dotenv import load_dotenv
import time
import base64

# Load environment variables
load_dotenv()

# Configure Gemini AI
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# Initialize text-to-speech
tts_engine = pyttsx3.init()
tts_engine.setProperty('rate', 150)

def speak_text(text):
    """Speak text in background thread"""
    def speak():
        tts_engine.say(text)
        tts_engine.runAndWait()
    thread = threading.Thread(target=speak, daemon=True)
    thread.start()
    return thread

def generate_audio_from_text(text: str):
    """Generate audio (MP3 format) from text using gTTS"""
    try:
        print(f"🎵 Starting audio generation for text: {text[:50]}...")
        from gtts import gTTS
        if not text or len(text.strip()) == 0:
            print(f"⚠️  Text is empty, returning None")
            return None
        
        # Create temporary file for audio
        import tempfile
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
            tmp_path = tmp.name
        
        print(f"📁 Temp file created at: {tmp_path}")
        
        # Generate audio
        print(f"🎤 Calling gTTS with text length: {len(text)}")
        tts = gTTS(text, lang='en', slow=False)
        print(f"✓ gTTS object created")
        
        tts.save(tmp_path)
        print(f"✓ Audio file saved")
        
        # Read and encode as base64
        with open(tmp_path, 'rb') as audio_file:
            audio_data = audio_file.read()
        
        print(f"📊 Audio file size: {len(audio_data)} bytes")
        audio_base64 = base64.b64encode(audio_data).decode('utf-8')
        print(f"📊 Base64 encoded size: {len(audio_base64)} bytes")
        
        # Clean up
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
            print(f"🗑️  Temp file deleted")
        
        print(f"✓ Audio generated successfully!")
        return {
            'audio': audio_base64,
            'format': 'mp3',
            'text': text,
            'mime': 'audio/mpeg',
            'audio_base64': audio_base64,
            'data_url': f"data:audio/mpeg;base64,{audio_base64}"
        }
    except Exception as e:
        print(f"❌ Error generating audio: {e}")
        import traceback
        traceback.print_exc()
        return None

# ---------- Color Vision Deficiency Types ----------
CVD_TYPES = {
    'protanopia': 'Red-deficient (cannot see red well)',
    'deuteranopia': 'Green-deficient (cannot see green well)',
    'tritanopia': 'Blue-deficient (cannot see blue well)',
    'protanomaly': 'Weak red vision',
    'deuteranomaly': 'Weak green vision (most common)',
    'tritanomaly': 'Weak blue vision',
    'normal': 'Normal vision'
}

# ---------- Enhanced Color Analysis for CVD ----------

def bgr_to_hsv(bgr):
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

def calc_color_ratio_hsv(frame_bgr, lower, upper):
    """Calculate ratio of pixels in HSV range"""
    hsv = bgr_to_hsv(frame_bgr)
    mask = cv2.inRange(hsv, np.array(lower, dtype=np.uint8), np.array(upper, dtype=np.uint8))
    return float(np.count_nonzero(mask)) / float(mask.size) if mask.size > 0 else 0.0

def detect_dominant_colors(frame_bgr, k=8):
    """Detect dominant colors with K-means"""
    data = np.float32(frame_bgr.reshape(-1, 3))
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, labels, centers = cv2.kmeans(data, k, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
    unique, counts = np.unique(labels, return_counts=True)
    order = np.argsort(counts)[::-1]
    colors = []
    for idx in order:
        b, g, r = centers[unique[idx]].astype(int)
        pct = counts[idx] / len(labels) * 100
        colors.append({"bgr": (int(b), int(g), int(r)), "rgb": (int(r), int(g), int(b)), "pct": pct})
    return colors

# ---------- Food Assessment Functions ----------

def assess_freshness_texture(frame_bgr):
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

def assess_banana_advanced(frame_bgr):
    """Advanced banana ripeness assessment"""
    green = calc_color_ratio_hsv(frame_bgr, (35, 40, 40), (85, 255, 255))
    yellow = calc_color_ratio_hsv(frame_bgr, (20, 80, 80), (35, 255, 255))
    brown = calc_color_ratio_hsv(frame_bgr, (5, 50, 20), (20, 255, 120))
    
    texture = assess_freshness_texture(frame_bgr)
    
    if brown > 0.15:
        return "OVERRIPE: Brown spots detected. Best for smoothies or banana bread. Avoid if mushy."
    elif yellow > 0.20 and green < 0.10:
        return "RIPE: Yellow appearance, good to eat now. Perfect ripeness."
    elif green > 0.15:
        return "UNDERRIPE: Green appearance, needs 2-3 days to ripen. Will be firmer."
    else:
        return "RIPE: Yellow appearance detected. Ready to consume."

def assess_tomato_advanced(frame_bgr):
    """Advanced tomato ripeness assessment"""
    red = max(calc_color_ratio_hsv(frame_bgr, (0, 80, 80), (10, 255, 255)),
              calc_color_ratio_hsv(frame_bgr, (170, 80, 80), (180, 255, 255)))
    green = calc_color_ratio_hsv(frame_bgr, (35, 40, 40), (85, 255, 255))
    
    texture = assess_freshness_texture(frame_bgr)
    
    if red > 0.20:
        return "RIPE: Red appearance suggests ripeness. Should yield slightly to gentle pressure."
    elif green > 0.15:
        return "UNDERRIPE: Green appearance indicates unripe. Will be firm and less flavorful."
    else:
        return "Check firmness: Ripe tomatoes should be slightly soft, not hard."

def assess_meat_advanced(frame_bgr):
    """Advanced meat freshness and doneness assessment"""
    red = max(calc_color_ratio_hsv(frame_bgr, (0, 60, 60), (10, 255, 255)),
              calc_color_ratio_hsv(frame_bgr, (170, 60, 60), (180, 255, 255)))
    brown = calc_color_ratio_hsv(frame_bgr, (5, 50, 20), (25, 200, 160))
    gray = calc_color_ratio_hsv(frame_bgr, (0, 0, 0), (180, 40, 120))
    
    texture = assess_freshness_texture(frame_bgr)
    
    if gray > 0.15:
        return "SPOILED: Gray appearance indicates spoilage. DO NOT CONSUME. Check smell and discard if foul."
    elif brown > 0.20:
        return "COOKED: Brown appearance suggests well-cooked. Safe internal temperature should be 145-165°F."
    elif red > 0.15:
        return "RAW/UNDERCOOKED: Red/pink appearance. Cook to safe temperature (165°F chicken, 145°F beef)."
    else:
        return "Check texture and smell: Fresh meat should not be slimy or have foul odor."

def assess_produce_advanced(frame_bgr, item_type):
    """Advanced produce assessment - works generically for any food"""
    texture = assess_freshness_texture(frame_bgr)
    
    # If specific type requested, use specialized assessment
    if item_type == "banana":
        return assess_banana_advanced(frame_bgr)
    elif item_type == "tomato":
        return assess_tomato_advanced(frame_bgr)
    elif item_type == "meat":
        return assess_meat_advanced(frame_bgr)
    else:
        # Generic assessment that works for any food
        # Analyze color distribution to infer freshness
        hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
        
        # Count different color zones
        # Yellows/oranges (ripe produce)
        yellow_orange = calc_color_ratio_hsv(frame_bgr, (15, 60, 60), (35, 255, 255))
        # Greens (fresh/unripe)
        green = calc_color_ratio_hsv(frame_bgr, (35, 40, 40), (85, 255, 255))
        # Browns/dark (aged/spoiled)
        brown = calc_color_ratio_hsv(frame_bgr, (5, 30, 20), (25, 200, 160))
        # Reds (fresh/ripe)
        red = max(
            calc_color_ratio_hsv(frame_bgr, (0, 60, 60), (10, 255, 255)),
            calc_color_ratio_hsv(frame_bgr, (170, 60, 60), (180, 255, 255))
        )
        
        # Analyze texture
        smoothness = texture['smoothness']
        edge_density = texture['edge_density']
        
        # Decision logic based on color and texture
        assessment = []
        
        if brown > 0.20 and edge_density > 0.20:
            return "SPOILED: Dark spots and high wrinkles detected. Discard to avoid contamination."
        
        if texture['is_fresh']:
            if green > 0.25:
                return "UNDERRIPE: Green tones with fresh texture. Will ripen in 1-3 days."
            elif yellow_orange > 0.25:
                return "RIPE: Yellow/orange tones with fresh smooth texture. Ready to eat."
            elif red > 0.25:
                return "FRESH/RIPE: Red tones with fresh texture. Safe and ready to consume."
            else:
                return "Appears FRESH based on smooth texture and pattern analysis. Ready to eat."
        else:
            if edge_density > 0.20:
                return "AGING: Wrinkles and spots detected. Still likely safe but use soon."
            else:
                return "Check firmness: Texture analysis suggests possible aging. Inspect carefully."

# ---------- AI-Powered Analysis ----------

def ai_analyze_food(frame_bgr, item_type, cvd_type='normal'):
    """Use Gemini AI for comprehensive food analysis - auto-detects food type"""
    if not GEMINI_API_KEY:
        return None
    
    try:
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        pil_image = PIL.Image.fromarray(frame_rgb)
        
        cvd_context = CVD_TYPES.get(cvd_type, 'normal vision')
        
        # Build prompt that auto-detects food if generic type given
        if item_type == "generic":
            prompt = f"""
        You are assisting a person with {cvd_context} in analyzing food freshness and safety.
        
        IMPORTANT: You MUST clearly identify and name what food this is in your first sentence.
        Example: "This is a banana."
        
        Then analyze focusing on NON-COLOR cues:
        1. Texture and surface patterns (smooth, wrinkled, spotted, bruised)
        2. Shape, firmness indicators, and structural integrity
        3. Visual patterns that clearly indicate freshness or spoilage
        4. For produce: ripeness indicators (firmness, wrinkles, spots)
        5. For meat: doneness and freshness (pattern, texture)
        6. Safety concerns: mold, discoloration, unusual spots
        
        Format your response EXACTLY like this with NO symbols or markdown:
        [Food name]. [State - is it ripe, fresh, overripe, etc]. [Visual observations]. [Safety recommendation and storage tip].
        
        Example: "This is a banana. It is overripe. The skin has brown spots and the stem is shriveled. Best used for baking or smoothies."
        
        Keep it simple, friendly, and to the point (2-3 sentences max).
        """
        else:
            prompt = f"""
        You are assisting a person with {cvd_context} in analyzing food freshness and safety.
        
        Analyze this {item_type} focusing on NON-COLOR cues:
        1. Texture and surface patterns (smooth, wrinkled, spotted, bruised)
        2. Shape, firmness indicators, and structural integrity
        3. Visual patterns that clearly indicate freshness or spoilage
        4. For produce: ripeness indicators (firmness, wrinkles, spots)
        5. For meat: doneness and freshness indicators (pattern, texture)
        6. Safety concerns: mold, discoloration, unusual spots
        
        Format your response EXACTLY like this with NO symbols or markdown:
        [State - is it ripe, fresh, overripe, etc]. [Visual observations]. [Safety recommendation and storage tip].
        
        Example: "It is overripe. The skin has brown spots and the stem is shriveled. Best used for baking or smoothies."
        
        Keep it simple, friendly, and to the point (2-3 sentences max).
        """
        
        model = genai.GenerativeModel('gemini-2.5-flash')
        response = model.generate_content([pil_image, prompt])
        
        if response and response.text:
            # Clean up the text - remove any remaining markdown symbols
            clean_text = response.text
            # Remove ** ** for bold
            clean_text = clean_text.replace('**', '')
            # Remove -- for strikethrough
            clean_text = clean_text.replace('--', '')
            # Remove __ for underline
            clean_text = clean_text.replace('__', '')
            # Remove ``` code blocks
            clean_text = clean_text.replace('```', '')
            # Remove excess whitespace/newlines
            clean_text = ' '.join(clean_text.split())
            
            return clean_text
        return None
    except Exception as e:
        print(f"AI analysis error: {e}")
        return None

# ---------- Video Processing ----------

def process_video_frame(frame, item_type, cvd_type, show_analysis=True):
    """Process a single video frame"""
    # Get assessment
    assessment = assess_produce_advanced(frame, item_type)
    ai_analysis = ai_analyze_food(frame, item_type, cvd_type) if GEMINI_API_KEY else None
    
    # Display on frame
    display_frame = frame.copy()
    
    y_offset = 30
    cv2.putText(display_frame, f"Item: {item_type.upper()}", (10, y_offset),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
    
    # Word wrap assessment
    words = assessment.split()
    lines = []
    current_line = []
    for word in words:
        test = ' '.join(current_line + [word])
        if cv2.getTextSize(test, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0][0] < 600:
            current_line.append(word)
        else:
            if current_line:
                lines.append(' '.join(current_line))
            current_line = [word]
    if current_line:
        lines.append(' '.join(current_line))
    
    for i, line in enumerate(lines[:3]):  # Max 3 lines
        cv2.putText(display_frame, line, (10, y_offset + 30 + i * 25),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
    
    return display_frame, assessment, ai_analysis

# ---------- Main Functions ----------

def analyze_image_file(image_path, item_type, cvd_type='normal'):
    """Analyze image from file path"""
    frame = cv2.imread(image_path)
    if frame is None:
        print(f"Could not load image: {image_path}")
        return
    
    assessment = assess_produce_advanced(frame, item_type)
    ai_analysis = ai_analyze_food(frame, item_type, cvd_type)
    
    print("\n" + "="*70)
    print("FOOD ANALYSIS (Colorblind-Friendly)")
    print("="*70)
    print(f"Item: {item_type}")
    print(f"CVD Type: {cvd_type}")
    print(f"\nAssessment: {assessment}")
    if ai_analysis:
        print(f"\nAI Analysis: {ai_analysis}")
    print("="*70)
    
    # Display
    display_frame, _, _ = process_video_frame(frame, item_type, cvd_type)
    cv2.imshow("Food Analysis", display_frame)
    cv2.waitKey(0)
    cv2.destroyAllWindows()
    
    return assessment, ai_analysis

def analyze_video_file(video_path, item_type, cvd_type='normal'):
    """Analyze video file frame by frame"""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"Could not open video: {video_path}")
        return
    
    print("Video analysis mode. Press 'q' to quit, 'a' to analyze current frame, SPACE to pause/resume")
    paused = False
    last_assessment = ""
    last_ai = None
    
    while True:
        if not paused:
            ret, frame = cap.read()
            if not ret:
                break
        
        display_frame, assessment, ai_analysis = process_video_frame(frame, item_type, cvd_type)
        
        cv2.putText(display_frame, "Press 'q': quit, 'a': analyze, SPACE: pause", 
                   (10, display_frame.shape[0] - 20),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
        
        cv2.imshow("Video Analysis", display_frame)
        
        key = cv2.waitKey(30) & 0xFF
        if key == ord('q'):
            break
        elif key == ord(' '):
            paused = not paused
        elif key == ord('a'):
            last_assessment = assessment
            last_ai = ai_analysis
            print(f"\nFrame Analysis: {assessment}")
            if ai_analysis:
                print(f"AI: {ai_analysis}")
    
    cap.release()
    cv2.destroyAllWindows()

def analyze_camera_realtime(item_type, cvd_type='normal'):
    """Real-time camera analysis"""
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open camera")
        return
    
    print("Real-time camera mode. Press 'q' to quit, 'a' to analyze, 's' to speak")
    last_assessment = ""
    last_ai = None
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        display_frame, assessment, ai_analysis = process_video_frame(frame, item_type, cvd_type)
        
        cv2.putText(display_frame, "Press 'q': quit, 'a': analyze, 's': speak", 
                   (10, display_frame.shape[0] - 20),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
        
        cv2.imshow("Real-time Food Analysis", display_frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('a'):
            last_assessment = assessment
            last_ai = ai_analysis
            print(f"\nAnalysis: {assessment}")
            if ai_analysis:
                print(f"AI: {ai_analysis}")
        elif key == ord('s'):
            to_speak = last_ai or last_assessment or "No analysis yet. Press 'a' to analyze."
            speak_text(to_speak)
    
    cap.release()
    cv2.destroyAllWindows()

# ---------- Main Entry Point ----------

if __name__ == "__main__":
    print("="*70)
    print("ADVANCED FOOD ASSISTANT FOR COLORBLIND USERS")
    print("="*70)
    print("\nSupported Input Types:")
    print("  1. Real-time camera")
    print("  2. Image file path")
    print("  3. Video file path")
    print("  4. Real-time video (camera)")
    
    input_type = input("\nSelect input type (1/2/3/4): ").strip()
    
    print("\nSelect item type:")
    print("  - banana")
    print("  - tomato")
    print("  - meat")
    print("  - generic")
    item_type = input("Enter type: ").strip().lower()
    
    print("\nSelect color vision type (for tailored analysis):")
    for key, desc in CVD_TYPES.items():
        print(f"  - {key}: {desc}")
    cvd_type = input("Enter CVD type (or 'normal'): ").strip().lower()
    if cvd_type not in CVD_TYPES:
        cvd_type = 'normal'
    
    if input_type == "1":
        analyze_camera_realtime(item_type, cvd_type)
    elif input_type == "2":
        image_path = input("Enter image path: ").strip().strip('"').strip("'")
        analyze_image_file(image_path, item_type, cvd_type)
    elif input_type == "3":
        video_path = input("Enter video path: ").strip().strip('"').strip("'")
        analyze_video_file(video_path, item_type, cvd_type)
    elif input_type == "4":
        analyze_camera_realtime(item_type, cvd_type)
    else:
        print("Invalid input type")
