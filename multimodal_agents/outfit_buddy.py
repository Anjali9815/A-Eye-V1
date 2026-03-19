import cv2
import numpy as np
import requests
import google.generativeai as genai
import base64, mimetypes, datetime
import os
from dotenv import load_dotenv
import PIL.Image
import threading
import pyttsx3

# Load environment variables
load_dotenv()

# --- Configuration ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")
CITY = os.getenv("CITY", "New York")

genai.configure(api_key=GEMINI_API_KEY)

# Initialize text-to-speech engine
tts_engine = pyttsx3.init()
tts_engine.setProperty('rate', 150)  # Speed of speech
tts_engine.setProperty('volume', 0.9)  # Volume level

def speak_text(text):
    """Speak text in a separate thread to avoid blocking"""
    def speak():
        tts_engine.say(text)
        tts_engine.runAndWait()
    
    thread = threading.Thread(target=speak)
    thread.start()
    return thread

def get_weather():
    url = f"http://api.openweathermap.org/data/2.5/weather?q={CITY}&appid={WEATHER_API_KEY}&units=metric"
    resp = requests.get(url)
    data = resp.json()
    temp = data["main"]["temp"]
    desc = data["weather"][0]["description"]
    return temp, desc

def load_image(image_path):
    """Load image from file path"""
    return PIL.Image.open(image_path)

def frame_to_image(frame):
    """Convert OpenCV frame to PIL Image"""
    # Convert BGR to RGB
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    return PIL.Image.fromarray(frame_rgb)

def extract_major_color(frame):
    pixels = np.float32(frame.reshape(-1, 3))
    n_colors = 3
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 200, 0.1)
    _, labels, palette = cv2.kmeans(pixels, n_colors, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
    _, counts = np.unique(labels, return_counts=True)
    dominant = palette[np.argmax(counts)].astype(int)
    return dominant

def describe_outfit_with_gemini(image, temp, weather_desc):
    prompt = f"""
    This is an outfit matching and weather advisor.
    Today's weather: '{weather_desc}', {temp}°C.
    Explain the key colors and visible clothing. Suggest what kind of clothes to wear for today's weather—give a helpful summary in plain language.
    """
    model = genai.GenerativeModel('gemini-2.5-flash')
    response = model.generate_content([image, prompt])
    return response.text

def main_image(image_path, temp, weather_desc):
    # Clean the image path (remove quotes if present)
    image_path = image_path.strip().strip('"').strip("'")
    
    # Read image with OpenCV for color detection
    frame = cv2.imread(image_path)
    if frame is None:
        raise FileNotFoundError(f"Could not read image from path: {image_path}")
    
    color = extract_major_color(frame)
    print(f"Detected dominant color (BGR): {color}")

    # Load image for Gemini
    image = load_image(image_path)
    desc = describe_outfit_with_gemini(image, temp, weather_desc)
    print("Gemini Outfit Description and Suggestion:\n")
    print(desc)

def main_camera(temp, weather_desc):
    """Capture a photo from camera and analyze outfit"""
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("Error: Could not open camera")
        return
    
    print("\nPress SPACE to capture and analyze your outfit")
    print("Press 'q' to quit\n")
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Display the current frame with instructions
        cv2.putText(frame, "Press SPACE to capture", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(frame, "Press 'q' to quit", (10, 70), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        cv2.imshow("Capture Your Outfit", frame)
        
        key = cv2.waitKey(1) & 0xFF
        
        if key == ord(' '):  # Space bar to capture
            print("Capturing image...")
            
            # Detect color
            color = extract_major_color(frame)
            print(f"\nDetected dominant color (BGR): {color}")
            
            # Convert to PIL Image for Gemini
            image = frame_to_image(frame)
            
            # Get Gemini description
            desc = describe_outfit_with_gemini(image, temp, weather_desc)
            print("\nGemini Outfit Description and Suggestion:\n")
            print(desc)
            print("\nPress 'q' to quit or SPACE to capture again\n")
            
        elif key == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()

def main_realtime_video(temp, weather_desc):
    """Real-time video mode with audio output"""
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("Error: Could not open camera")
        return
    
    print("\nReal-time Video Processing Mode")
    print("Press 'q' to quit\n")
    
    last_gemini = datetime.datetime.now()
    processing = False
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Extract dominant color for display
        color = extract_major_color(frame)
        cv2.putText(frame, f"Dominant color (BGR): {color}", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        # Show status
        if processing:
            cv2.putText(frame, "Processing outfit...", (10, 70), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        
        cv2.imshow("Real-time Outfit Analyzer", frame)

        # Analyze every 5 seconds
        if not processing and (datetime.datetime.now() - last_gemini).seconds >= 5:
            processing = True
            image = frame_to_image(frame)
            
            try:
                desc = describe_outfit_with_gemini(image, temp, weather_desc)
                print("\n" + "="*60)
                print("OUTFIT ANALYSIS")
                print("="*60)
                print(f"\n{desc}\n")
                print("="*60 + "\n")
                
                # Speak the description
                speak_text(desc)
                
            except Exception as e:
                print(f"Error during analysis: {e}")
            
            processing = False
            last_gemini = datetime.datetime.now()

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()

def main_video(temp, weather_desc):
    """Live video mode with continuous analysis (simple version)"""
    cap = cv2.VideoCapture(0)
    print("Press 'q' to quit. Gemini advice given every 5 seconds.")
    last_gemini = datetime.datetime.now()
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        color = extract_major_color(frame)
        cv2.putText(frame, f"Dominant color (BGR): {color}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.imshow("Clothing Color Detection", frame)

        if (datetime.datetime.now() - last_gemini).seconds > 5:
            image = frame_to_image(frame)
            desc = describe_outfit_with_gemini(image, temp, weather_desc)
            print("\nGemini Outfit Description:\n", desc)
            last_gemini = datetime.datetime.now()

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    cap.release()
    cv2.destroyAllWindows()

def main():
    print("Welcome to the Outfit & Weather Advisor!")
    temp, weather_desc = get_weather()
    print(f"\nToday's weather in {CITY}: {weather_desc}, {temp}°C\n")

    mode = input("Enter mode ('image', 'camera', 'realtime', or 'video'): ").strip().lower()
    if mode == "image":
        image_path = input("Enter clothing image path: ").strip().strip('"').strip("'")
        main_image(image_path, temp, weather_desc)
    elif mode == "camera":
        main_camera(temp, weather_desc)
    elif mode == "realtime":
        main_realtime_video(temp, weather_desc)
    elif mode == "video":
        main_video(temp, weather_desc)
    else:
        print("Invalid mode. Use 'image', 'camera', 'realtime', or 'video'.")

if __name__ == "__main__":
    main()
