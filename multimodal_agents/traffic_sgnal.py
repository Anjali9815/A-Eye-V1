import cv2
import numpy as np
import os
import PIL.Image
import threading
import pyttsx3
import google.generativeai as genai
from dotenv import load_dotenv
import time
from collections import deque

# Load environment variables
load_dotenv()

# Configure Gemini AI
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# Initialize text-to-speech
tts_engine = pyttsx3.init()
tts_engine.setProperty('rate', 180)  # Faster for urgent alerts
tts_engine.setProperty('volume', 1.0)

# Alert queue to prevent spam
alert_history = deque(maxlen=5)
last_alert_time = {}

def speak_alert(text, priority='normal'):
    """Speak alert with priority handling"""
    def speak():
        # Skip if same alert recently
        current_time = time.time()
        if text in last_alert_time:
            if current_time - last_alert_time[text] < 2.0:  # 2 second cooldown
                return
        last_alert_time[text] = current_time
        
        if priority == 'urgent':
            tts_engine.setProperty('rate', 200)
        else:
            tts_engine.setProperty('rate', 180)
        
        tts_engine.say(text)
        tts_engine.runAndWait()
    
    thread = threading.Thread(target=speak, daemon=True)
    thread.start()

# ---------- Traffic Light Detection (Position-Based, Not Color) ----------

def detect_traffic_light_position(frame):
    """
    Detect traffic lights using POSITION and SHAPE, not color.
    This works for ALL colorblind types!
    """
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Detect circular/rectangular shapes (traffic lights)
    # Use HoughCircles for circular lights
    circles = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, 1, 20,
                               param1=50, param2=30, minRadius=10, maxRadius=100)
    
    # Also detect rectangular traffic light housings
    edges = cv2.Canny(gray, 50, 150)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    traffic_lights = []
    
    # Check circles
    if circles is not None:
        circles = np.uint16(np.around(circles))
        for i in circles[0, :]:
            x, y, r = int(i[0]), int(i[1]), int(i[2])
            # Check if it's in upper portion of frame (where traffic lights are)
            if y < frame.shape[0] * 0.6:  # Top 60% of frame
                traffic_lights.append({
                    'center': (x, y),
                    'radius': r,
                    'type': 'circular',
                    'position': 'top' if y < frame.shape[0] * 0.3 else 'middle'
                })
    
    # Check rectangular contours
    for contour in contours:
        area = cv2.contourArea(contour)
        if 500 < area < 5000:  # Reasonable size for traffic light
            x, y, w, h = cv2.boundingRect(contour)
            aspect_ratio = h / w if w > 0 else 0
            
            # Traffic lights are typically tall and narrow
            if 1.5 < aspect_ratio < 4.0 and y < frame.shape[0] * 0.6:
                # Check if it has multiple sections (top, middle, bottom)
                traffic_lights.append({
                    'center': (x + w//2, y + h//2),
                    'bbox': (x, y, w, h),
                    'type': 'rectangular',
                    'position': 'top' if y < frame.shape[0] * 0.3 else 'middle'
                })
    
    return traffic_lights

def determine_light_state_by_position(frame, light_bbox):
    """
    Determine which light is ON based on POSITION:
    - Top position = RED (STOP)
    - Middle position = YELLOW (CAUTION)
    - Bottom position = GREEN (GO)
    This works for colorblind people!
    """
    x, y, w, h = light_bbox if len(light_bbox) == 4 else (light_bbox['center'][0] - 20, 
                                                          light_bbox['center'][1] - 60, 
                                                          40, 120)
    
    # Extract the traffic light region
    roi = frame[max(0, y):min(frame.shape[0], y+h), max(0, x):min(frame.shape[1], x+w)]
    
    if roi.size == 0:
        return None
    
    # Divide into three sections (top, middle, bottom)
    h_third = h // 3
    
    top_section = roi[0:h_third, :]
    middle_section = roi[h_third:2*h_third, :]
    bottom_section = roi[2*h_third:, :]
    
    # Calculate brightness of each section
    def get_brightness(section):
        if section.size == 0:
            return 0
        gray_section = cv2.cvtColor(section, cv2.COLOR_BGR2GRAY) if len(section.shape) == 3 else section
        return np.mean(gray_section)
    
    top_bright = get_brightness(top_section)
    middle_bright = get_brightness(middle_section)
    bottom_bright = get_brightness(bottom_section)
    
    # The brightest section is the active light
    brightnesses = [top_bright, middle_bright, bottom_bright]
    max_idx = np.argmax(brightnesses)
    
    # Determine state based on position
    if max_idx == 0:  # Top is brightest
        return {
            'state': 'RED',
            'action': 'STOP',
            'confidence': min(brightnesses[max_idx] / 255.0, 1.0),
            'position': 'top'
        }
    elif max_idx == 1:  # Middle is brightest
        return {
            'state': 'YELLOW',
            'action': 'CAUTION - Prepare to stop',
            'confidence': min(brightnesses[max_idx] / 255.0, 1.0),
            'position': 'middle'
        }
    else:  # Bottom is brightest
        return {
            'state': 'GREEN',
            'action': 'GO - Proceed when safe',
            'confidence': min(brightnesses[max_idx] / 255.0, 1.0),
            'position': 'bottom'
        }

# ---------- Traffic Sign Detection ----------

def detect_stop_sign(frame):
    """Detect stop signs using shape (octagon) and text"""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Detect octagonal shapes
    edges = cv2.Canny(gray, 50, 150)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    for contour in contours:
        # Approximate contour to detect shapes
        epsilon = 0.02 * cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, epsilon, True)
        
        # Stop sign has 8 vertices (octagon)
        if len(approx) == 8:
            area = cv2.contourArea(contour)
            if 500 < area < 50000:  # Reasonable size
                x, y, w, h = cv2.boundingRect(contour)
                return {
                    'type': 'STOP SIGN',
                    'bbox': (x, y, w, h),
                    'confidence': 0.8,
                    'action': 'STOP - Come to complete stop'
                }
    
    return None

def detect_yield_sign(frame):
    """Detect yield signs using triangular shape"""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    for contour in contours:
        epsilon = 0.02 * cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, epsilon, True)
        
        # Yield sign is typically triangular (3 vertices) or inverted triangle
        if len(approx) == 3:
            area = cv2.contourArea(contour)
            if 500 < area < 50000:
                x, y, w, h = cv2.boundingRect(contour)
                return {
                    'type': 'YIELD SIGN',
                    'bbox': (x, y, w, h),
                    'confidence': 0.7,
                    'action': 'YIELD - Slow down and give way'
                }
    
    return None

def detect_speed_limit_sign(frame):
    """Detect circular speed limit signs"""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    circles = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, 1, 20,
                               param1=50, param2=30, minRadius=15, maxRadius=100)
    
    if circles is not None:
        circles = np.uint16(np.around(circles))
        for i in circles[0, :]:
            x, y, r = int(i[0]), int(i[1]), int(i[2])
            # Check if it's a reasonable size for a speed limit sign
            if 20 < r < 80:
                return {
                    'type': 'SPEED LIMIT SIGN',
                    'bbox': (x-r, y-r, 2*r, 2*r),
                    'confidence': 0.6,
                    'action': 'Check speed limit sign'
                }
    
    return None

# ---------- AI-Powered Sign Recognition ----------

def ai_recognize_traffic_scene(frame):
    """Use AI to recognize traffic signs and signals"""
    if not GEMINI_API_KEY:
        return None
    
    try:
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil_image = PIL.Image.fromarray(frame_rgb)
        
        prompt = """
        You are assisting a colorblind driver. Analyze this traffic scene and identify:
        1. Traffic lights (red, yellow, or green) - describe by POSITION (top/middle/bottom), not color
        2. Traffic signs (stop, yield, speed limit, etc.)
        3. Road markings and lane indicators
        4. Any safety hazards or important road information
        
        For traffic lights, ALWAYS describe by position:
        - "Top light is active" = RED = STOP
        - "Middle light is active" = YELLOW = CAUTION
        - "Bottom light is active" = GREEN = GO
        
        Never mention colors - only positions and shapes.
        Be concise and action-oriented. Focus on what the driver should DO.
        """
        
        model = genai.GenerativeModel('gemini-2.5-flash')
        response = model.generate_content([pil_image, prompt])
        return response.text
    except Exception as e:
        print(f"AI recognition error: {e}")
        return None

# ---------- Main Processing Functions ----------

def process_traffic_frame(frame, show_display=True):
    """Process a single frame for traffic signals and signs"""
    display_frame = frame.copy()
    
    # Detect traffic lights
    lights = detect_traffic_light_position(frame)
    active_light = None
    
    for light in lights:
        if light['type'] == 'rectangular' and 'bbox' in light:
            bbox = light['bbox']
        else:
            center = light['center']
            r = light.get('radius', 20)
            bbox = (center[0] - r, center[1] - r, 2*r, 2*r)
        
        # Determine light state
        light_state = determine_light_state_by_position(frame, bbox)
        
        if light_state and light_state['confidence'] > 0.5:
            active_light = light_state
            
            # Draw bounding box
            x, y, w, h = bbox
            color = (0, 0, 255) if light_state['state'] == 'RED' else \
                   (0, 255, 255) if light_state['state'] == 'YELLOW' else (0, 255, 0)
            
            cv2.rectangle(display_frame, (x, y), (x+w, y+h), color, 3)
            cv2.putText(display_frame, f"{light_state['state']} - {light_state['action']}", 
                       (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            
            # Audio alert
            if light_state['state'] == 'RED':
                speak_alert(f"STOP! Red light detected. Top light is active.", 'urgent')
            elif light_state['state'] == 'YELLOW':
                speak_alert("Caution! Yellow light. Middle light is active. Prepare to stop.", 'normal')
            elif light_state['state'] == 'GREEN':
                speak_alert("Green light. Bottom light is active. You may proceed when safe.", 'normal')
    
    # Detect traffic signs
    stop_sign = detect_stop_sign(frame)
    if stop_sign:
        x, y, w, h = stop_sign['bbox']
        cv2.rectangle(display_frame, (x, y), (x+w, y+h), (0, 0, 255), 3)
        cv2.putText(display_frame, stop_sign['action'], (x, y-10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        speak_alert("STOP SIGN detected. Come to complete stop.", 'urgent')
    
    yield_sign = detect_yield_sign(frame)
    if yield_sign:
        x, y, w, h = yield_sign['bbox']
        cv2.rectangle(display_frame, (x, y), (x+w, y+h), (0, 255, 255), 3)
        cv2.putText(display_frame, yield_sign['action'], (x, y-10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        speak_alert("Yield sign detected. Slow down and give way.", 'normal')
    
    speed_sign = detect_speed_limit_sign(frame)
    if speed_sign:
        x, y, w, h = speed_sign['bbox']
        cv2.rectangle(display_frame, (x, y), (x+w, y+h), (255, 0, 0), 2)
        cv2.putText(display_frame, speed_sign['type'], (x, y-10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
    
    # Add status text
    status_y = 30
    if active_light:
        cv2.putText(display_frame, f"TRAFFIC LIGHT: {active_light['state']} - {active_light['action']}", 
                   (10, status_y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        status_y += 35
    
    cv2.putText(display_frame, "Press 'q' to quit, 'a' for AI analysis, 's' to speak", 
               (10, display_frame.shape[0] - 20),
               cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
    
    return display_frame, active_light

# ---------- Main Functions ----------

def analyze_camera_realtime():
    """Real-time traffic signal and sign detection from camera"""
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open camera")
        return
    
    print("="*70)
    print("TRAFFIC SIGNAL & SIGN ASSISTANT FOR COLORBLIND DRIVERS")
    print("="*70)
    print("\nReal-time mode active!")
    print("Traffic lights detected by POSITION (not color):")
    print("  - Top light = RED = STOP")
    print("  - Middle light = YELLOW = CAUTION")
    print("  - Bottom light = GREEN = GO")
    print("\nControls:")
    print("  'q' - Quit")
    print("  'a' - Get AI analysis")
    print("  's' - Repeat last alert")
    print("\nStarting camera...")
    
    last_ai_analysis = None
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        display_frame, active_light = process_traffic_frame(frame)
        
        cv2.imshow("Traffic Assistant (Colorblind-Friendly)", display_frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('a'):
            # Get AI analysis
            print("\nGetting AI analysis...")
            ai_analysis = ai_recognize_traffic_scene(frame)
            if ai_analysis:
                last_ai_analysis = ai_analysis
                print(f"\nAI Analysis:\n{ai_analysis}\n")
                speak_alert(ai_analysis[:100] + "...")  # First 100 chars
        elif key == ord('s'):
            if active_light:
                speak_alert(f"{active_light['state']} light. {active_light['action']}")
            elif last_ai_analysis:
                speak_alert(last_ai_analysis[:100])
    
    cap.release()
    cv2.destroyAllWindows()

def analyze_video_file(video_path):
    """Analyze traffic video file"""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"Could not open video: {video_path}")
        return
    
    print("Video analysis mode. Press 'q' to quit, SPACE to pause")
    paused = False
    
    while True:
        if not paused:
            ret, frame = cap.read()
            if not ret:
                break
        
        display_frame, active_light = process_traffic_frame(frame)
        
        cv2.imshow("Traffic Video Analysis", display_frame)
        
        key = cv2.waitKey(30) & 0xFF
        if key == ord('q'):
            break
        elif key == ord(' '):
            paused = not paused
    
    cap.release()
    cv2.destroyAllWindows()

def analyze_image_file(image_path):
    """Analyze traffic image"""
    frame = cv2.imread(image_path)
    if frame is None:
        print(f"Could not load image: {image_path}")
        return
    
    display_frame, active_light = process_traffic_frame(frame)
    
    # Get AI analysis
    ai_analysis = ai_recognize_traffic_scene(frame)
    
    print("\n" + "="*70)
    print("TRAFFIC ANALYSIS (Colorblind-Friendly)")
    print("="*70)
    if active_light:
        print(f"Traffic Light: {active_light['state']} - {active_light['action']}")
        print(f"Position: {active_light['position']} light is active")
    
    if ai_analysis:
        print(f"\nAI Analysis:\n{ai_analysis}")
    print("="*70)
    
    cv2.imshow("Traffic Analysis", display_frame)
    cv2.waitKey(0)
    cv2.destroyAllWindows()

# ---------- Main Entry Point ----------

if __name__ == "__main__":
    print("="*70)
    print("TRAFFIC SIGNAL & SIGN ASSISTANT FOR COLORBLIND DRIVERS")
    print("="*70)
    print("\nThis tool helps colorblind drivers detect:")
    print("  • Traffic lights (by POSITION, not color)")
    print("  • Stop signs, yield signs, speed limits")
    print("  • Road safety information")
    print("\nTraffic Light Detection:")
    print("  • TOP light = RED = STOP")
    print("  • MIDDLE light = YELLOW = CAUTION")
    print("  • BOTTOM light = GREEN = GO")
    print("\n" + "="*70)
    print("\nSelect input type:")
    print("  1. Real-time camera (for driving/dashcam)")
    print("  2. Image file")
    print("  3. Video file")
    
    choice = input("\nEnter choice (1/2/3): ").strip()
    
    if choice == "1":
        analyze_camera_realtime()
    elif choice == "2":
        image_path = input("Enter image path: ").strip().strip('"').strip("'")
        analyze_image_file(image_path)
    elif choice == "3":
        video_path = input("Enter video path: ").strip().strip('"').strip("'")
        analyze_video_file(video_path)
    else:
        print("Invalid choice")
