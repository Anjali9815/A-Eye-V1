import cv2
import numpy as np
import threading
import pyttsx3
import google.generativeai as genai
import os
from dotenv import load_dotenv
import PIL.Image

# Load environment variables
load_dotenv()

# Configure Gemini AI
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# Dictionary of color names with RGB/BGR ranges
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

def rgb_to_color_name(r, g, b):
    """Convert RGB to color name using the dictionary"""
    hsv = cv2.cvtColor(np.uint8([[[b, g, r]]]), cv2.COLOR_BGR2HSV)[0][0]
    h, s, v = hsv
    
    for color_name, (lower, upper, _) in COLOR_DICTIONARY.items():
        if lower[0] <= h <= upper[0] and lower[1] <= s <= upper[1] and lower[2] <= v <= upper[2]:
            return color_name
    
    return 'unknown'

def describe_colors_with_ai(frame, detected_colors):
    """Use Gemini AI to provide natural language description of colors for colorblind people"""
    if not GEMINI_API_KEY:
        return None
    
    try:
        # Convert frame to PIL Image for Gemini
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil_image = PIL.Image.fromarray(frame_rgb)
        
        # Create prompt for colorblind assistance
        color_list = ", ".join([f"{c['name']} ({c['percentage']:.1f}%)" for c in detected_colors[:3]])
        
        prompt = f"""
        You are a color vision assistant helping a colorblind person. 
        Detected colors in this image: {color_list}
        
        Describe what you see in this image in a way that is helpful for someone with color vision deficiency. 
        Focus on:
        1. What objects or items are visible
        2. The main color themes (describe them in natural language)
        3. Any patterns, text, or important visual elements
        4. Practical information about what's in the frame
        
        Be concise but informative. Keep it under 2-3 sentences.
        """
        
        model = genai.GenerativeModel('gemini-2.5-flash')
        response = model.generate_content([pil_image, prompt])
        return response.text
    except Exception as e:
        print(f"AI description error: {e}")
        return None

def colorblind_simulation(frame, cb_type='protanopia'):
    """
    Simulate colorblindness to show what colorblind people see
    
    Types:
    - 'protanopia': Missing red cones (severe red deficiency)
    - 'protanomaly': Weak red cones (mild red deficiency)
    - 'deuteranopia': Missing green cones (severe green deficiency)
    - 'deuteranomaly': Weak green cones (mild green deficiency - most common)
    - 'tritanopia': Missing blue cones (severe blue deficiency)
    - 'tritanomaly': Weak blue cones (mild blue deficiency)
    """
    # Convert to RGB for processing
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    if cb_type == 'protanopia':
        # Missing red cones (severe)
        transform = np.array([
            [0.56667, 0.43333, 0.00000],
            [0.55833, 0.44167, 0.00000],
            [0.00000, 0.24167, 0.75833]
        ])
    elif cb_type == 'protanomaly':
        # Weak red cones (mild)
        transform = np.array([
            [0.81700, 0.18300, 0.00000],
            [0.33300, 0.66700, 0.00000],
            [0.00000, 0.12500, 0.87500]
        ])
    elif cb_type == 'deuteranopia':
        # Missing green cones (severe)
        transform = np.array([
            [0.62500, 0.37500, 0.00000],
            [0.70000, 0.30000, 0.00000],
            [0.00000, 0.30000, 0.70000]
        ])
    elif cb_type == 'deuteranomaly':
        # Weak green cones (mild - most common type)
        transform = np.array([
            [0.80000, 0.20000, 0.00000],
            [0.25833, 0.74167, 0.00000],
            [0.00000, 0.14167, 0.85833]
        ])
    elif cb_type == 'tritanopia':
        # Missing blue cones (severe)
        transform = np.array([
            [0.95047, 0.00000, 0.00000],
            [0.00000, 1.00000, 0.00000],
            [0.00000, 0.00000, 1.00000]
        ])
    elif cb_type == 'tritanomaly':
        # Weak blue cones (mild - rare)
        transform = np.array([
            [0.96700, 0.03300, 0.00000],
            [0.00000, 0.73300, 0.26700],
            [0.00000, 0.18300, 0.81700]
        ])
    else:
        return frame
    
    # Apply transformation
    shape = rgb.shape
    flat = rgb.reshape(-1, 3)
    converted = flat @ transform.T
    converted = np.clip(converted, 0, 255).astype(np.uint8)
    result = converted.reshape(shape)
    
    return cv2.cvtColor(result, cv2.COLOR_RGB2BGR)

def detect_dominant_colors(frame, k=10):
    """Detect dominant colors in an image using K-means clustering with more clusters for better shade variance"""
    # Reshape image to be a list of pixels
    data = np.float32(frame.reshape(-1, 3))
    
    # Define criteria and apply kmeans with more iterations for better convergence
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, labels, centers = cv2.kmeans(data, k, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
    
    # Count labels
    unique, counts = np.unique(labels, return_counts=True)
    
    # Sort by count
    sorted_indices = np.argsort(counts)[::-1]
    
    colors_with_names = []
    seen_colors = set()  # Track similar colors to avoid duplicates
    
    for idx in sorted_indices:
        b, g, r = centers[unique[idx]].astype(int)
        
        # Round colors to reduce similar shades being counted separately
        # This groups similar shades together
        rounded_color = (round(b/20)*20, round(g/20)*20, round(r/20)*20)
        
        color_name = rgb_to_color_name(r, g, b)
        percentage = (counts[idx] / len(labels)) * 100
        
        # Only add if significantly different or enough pixels
        if (rounded_color not in seen_colors) or (percentage > 5):
            seen_colors.add(rounded_color)
            
            # Provide more descriptive color names with shade info
            shade_name = get_detailed_color_name(r, g, b)
            
            colors_with_names.append({
                'color': (int(b), int(g), int(r)),
                'name': shade_name,
                'percentage': percentage
            })
    
    return colors_with_names

def get_detailed_color_name(r, g, b):
    """Get more detailed color name including shade information"""
    base_name = rgb_to_color_name(r, g, b)
    
    # Add shade description
    brightness = (r + g + b) / 3
    
    if brightness < 50:
        shade = "dark "
    elif brightness < 120:
        shade = "medium "
    elif brightness > 200:
        shade = "light "
    else:
        shade = ""
    
    # Add saturation description
    saturation = max(r, g, b) - min(r, g, b)
    
    if saturation < 30:
        if brightness < 100:
            return "dark gray"
        elif brightness > 150:
            return "light gray"
        else:
            return "gray"
    
    return shade + base_name

def draw_color_info(frame, colors_info):
    """Draw color information on the frame"""
    y_offset = 30
    line_height = 30
    
    cv2.putText(frame, "Color Detection:", (10, y_offset), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    
    # Show top 5 colors instead of 3 for better variety
    for idx, color_info in enumerate(colors_info[:5]):  # Show top 5 colors
        color_name = color_info['name']
        percentage = color_info['percentage']
        color_rgb = color_info['color']
        
        y_pos = y_offset + (idx + 1) * line_height
        
        # Draw color box
        cv2.rectangle(frame, (10, y_pos - 20), (40, y_pos), color_rgb, -1)
        
        # Draw text
        text = f"{color_name}: {percentage:.1f}%"
        cv2.putText(frame, text, (50, y_pos - 5), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
    
    return frame

def main_color_assistant():
    """Main function for color assistant - helps colorblind people identify colors"""
    print("Color Vision Assistant")
    print("Helping people with color vision deficiency identify colors")
    print("\nControls:")
    print("  'q' - quit")
    print("  's' - toggle colorblindness simulation")
    print("  'a' - announce current colors")
    print("  'd' - get AI description of scene")
    
    cap = cv2.VideoCapture(0)
    
    if not cap.isOpened():
        print("Error: Could not open camera")
        return
    
    # Initialize text-to-speech
    tts = pyttsx3.init()
    tts.setProperty('rate', 150)
    
    # Colorblind simulation settings
    simulate_mode = False
    cb_type = 'protanopia'
    last_description = ""
    last_desc_time = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Detect dominant colors with more clusters for better shade variance
        colors_info = detect_dominant_colors(frame, k=10)
        
        # Draw color information
        frame_with_info = draw_color_info(frame.copy(), colors_info)
        
        # Show AI description
        import time
        current_time = time.time()
        if last_description:
            # Show last AI description
            y_pos = 150
            words = last_description.split()
            lines = []
            current_line = []
            
            # Word wrap the description
            for word in words:
                test_line = ' '.join(current_line + [word])
                if cv2.getTextSize(test_line, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0][0] < 600:
                    current_line.append(word)
                else:
                    lines.append(' '.join(current_line))
                    current_line = [word]
            lines.append(' '.join(current_line))
            
            for idx, line in enumerate(lines[:3]):  # Show max 3 lines
                cv2.putText(frame_with_info, line, (10, y_pos + idx * 25),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)
        
        # Show simulation or normal view
        if simulate_mode:
            frame_with_info = colorblind_simulation(frame_with_info, cb_type)
            cv2.putText(frame_with_info, f"Simulating: {cb_type}", (10, frame_with_info.shape[0] - 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        
        # Instructions
        cv2.putText(frame_with_info, "Press 'd' for AI description, 's' to simulate, 'a' to announce, 'q' to quit",
                   (10, frame_with_info.shape[0] - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
        
        cv2.imshow("Color Vision Assistant (AI-Powered)", frame_with_info)
        
        key = cv2.waitKey(1) & 0xFF
        
        if key == ord('q'):
            break
        elif key == ord('s'):
            simulate_mode = not simulate_mode
        elif key == ord('a'):
            # Announce current colors
            top_color = colors_info[0]['name'] if colors_info else "unknown"
            announcement = f"The dominant color is {top_color}"
            print(announcement)
            tts.say(announcement)
            tts.runAndWait()
        elif key == ord('d'):
            # Get AI description
            print("\nGetting AI description...")
            desc = describe_colors_with_ai(frame, colors_info)
            if desc:
                last_description = desc
                last_desc_time = current_time
                print(f"\nAI Description: {desc}\n")
                # Speak the description
                tts.say(desc)
                tts.runAndWait()
            else:
                print("AI description not available (check API key)")
    
    cap.release()
    cv2.destroyAllWindows()

def analyze_image_color(image_path):
    """Analyze a saved image and identify colors with AI enhancement"""
    print("Analyzing image for color identification...")
    
    frame = cv2.imread(image_path)
    if frame is None:
        print(f"Could not load image: {image_path}")
        return
    
    colors_info = detect_dominant_colors(frame, k=5)
    
    print("\n" + "="*60)
    print("COLOR ANALYSIS FOR COLORBLIND ASSISTANCE")
    print("="*60)
    
    for idx, color_info in enumerate(colors_info):
        print(f"{idx + 1}. {color_info['name'].upper()}: {color_info['percentage']:.2f}%")
        print(f"   RGB: {color_info['color']}")
    
    print("="*60)
    
    # Get AI description if available
    if GEMINI_API_KEY:
        print("\nGetting AI-enhanced description...")
        ai_desc = describe_colors_with_ai(frame, colors_info)
        if ai_desc:
            print(f"\nAI Description:\n{ai_desc}")
    
    # Draw and display results
    result_frame = draw_color_info(frame.copy(), colors_info)
    cv2.imshow("Color Analysis (AI-Enhanced)", result_frame)
    cv2.waitKey(0)
    cv2.destroyAllWindows()

def compare_colorblind_views(image_path):
    """Compare normal view with all 6 types of colorblind simulations"""
    print("Comparing normal vs all colorblind types...")
    print("Loading: Protanopia, Protanomaly, Deuteranopia, Deuteranomaly, Tritanopia, Tritanomaly...")
    
    original = cv2.imread(image_path)
    if original is None:
        print(f"Could not load image: {image_path}")
        return
    
    print("Generating simulations...")
    
    # Resize to fit 6 views (2x3 grid)
    scale = 0.4  # Scale down to fit more images
    h, w = original.shape[:2]
    original_resized = cv2.resize(original, (int(w * scale), int(h * scale)))
    
    # Create all 6 simulations
    protanopia = colorblind_simulation(original, 'protanopia')
    protanopia = cv2.resize(protanopia, (int(w * scale), int(h * scale)))
    
    protanomaly = colorblind_simulation(original, 'protanomaly')
    protanomaly = cv2.resize(protanomaly, (int(w * scale), int(h * scale)))
    
    deuteranopia = colorblind_simulation(original, 'deuteranopia')
    deuteranopia = cv2.resize(deuteranopia, (int(w * scale), int(h * scale)))
    
    deuteranomaly = colorblind_simulation(original, 'deuteranomaly')
    deuteranomaly = cv2.resize(deuteranomaly, (int(w * scale), int(h * scale)))
    
    tritanopia = colorblind_simulation(original, 'tritanopia')
    tritanopia = cv2.resize(tritanopia, (int(w * scale), int(h * scale)))
    
    tritanomaly = colorblind_simulation(original, 'tritanomaly')
    tritanomaly = cv2.resize(tritanomaly, (int(w * scale), int(h * scale)))
    
    # Create a 3x3 grid to show all 7 views (normal + 6 colorblind types)
    # Empty spaces for missing 2 views
    empty_space = np.zeros_like(original_resized)
    
    row1 = np.hstack([original_resized, protanopia, protanomaly])
    row2 = np.hstack([deuteranopia, deuteranomaly, tritanopia])
    row3 = np.hstack([tritanomaly, empty_space, empty_space])
    result1 = np.vstack([row1, row2, row3])
    
    # Add labels with descriptions
    label_y = 25
    font_scale = 0.5
    thickness = 1
    
    # Row 1 labels
    cv2.putText(result1, "Normal", (10, label_y), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), thickness)
    cv2.putText(result1, "Protanopia", (original_resized.shape[1] + 10, label_y), 
                cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), thickness)
    cv2.putText(result1, "Protanomaly", (original_resized.shape[1] * 2 + 10, label_y), 
                cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), thickness)
    
    # Row 2 labels
    cv2.putText(result1, "Deuteranopia", (10, original_resized.shape[0] + label_y), 
                cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), thickness)
    cv2.putText(result1, "Deuteranomaly", (original_resized.shape[1] + 10, original_resized.shape[0] + label_y), 
                cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), thickness)
    cv2.putText(result1, "Tritanopia", (original_resized.shape[1] * 2 + 10, original_resized.shape[0] + label_y), 
                cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), thickness)
    
    # Row 3 label
    cv2.putText(result1, "Tritanomaly", (10, original_resized.shape[0] * 2 + label_y), 
                cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), thickness)
    
    # Add info text
    info_text = "All 6 colorblind types + Normal (7 total views) | Press any key to close"
    cv2.putText(result1, info_text, (10, result1.shape[0] - 10), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
    
    cv2.imshow("Complete Colorblind Comparison (Normal + 6 Types = 7 Views)", result1)
    cv2.waitKey(0)
    cv2.destroyAllWindows()
    
    print("\nDisplayed all 7 views:")
    print("1. Normal vision")
    print("2. Protanopia (Severe red deficiency)")
    print("3. Protanomaly (Mild red deficiency)")
    print("4. Deuteranopia (Severe green deficiency)")
    print("5. Deuteranomaly (Mild green deficiency - MOST COMMON)")
    print("6. Tritanopia (Severe blue deficiency)")
    print("7. Tritanomaly (Mild blue deficiency - rare)")

if __name__ == "__main__":
    print("="*70)
    print("COLOR VISION ASSISTANT FOR COLORBLIND PEOPLE")
    print("="*70)
    print("\nAbout: 8% of men and 0.5% of women have color vision deficiency")
    print("This tool helps identify colors by name and shows simulations")
    print("="*70)
    print("\nSupported Colorblind Types:")
    print("  - Protanopia (Missing red cones - severe)")
    print("  - Protanomaly (Weak red cones - mild)")
    print("  - Deuteranopia (Missing green cones - severe)")
    print("  - Deuteranomaly (Weak green cones - mild, MOST COMMON)")
    print("  - Tritanopia (Missing blue cones - severe)")
    print("  - Tritanomaly (Weak blue cones - mild)")
    print("="*70)
    print("\nChoose mode:")
    print("1. Live Camera (real-time color detection + AI assistance)")
    print("2. Analyze Image (identify colors in a photo)")
    print("3. Compare Views (see all 6 colorblind simulations)")
    
    choice = input("\nEnter choice (1/2/3): ").strip()
    
    if choice == "1":
        main_color_assistant()
    elif choice == "2":
        image_path = input("Enter image path: ").strip().strip('"').strip("'")
        analyze_image_color(image_path)
    elif choice == "3":
        image_path = input("Enter image path: ").strip().strip('"').strip("'")
        compare_colorblind_views(image_path)
    else:
        print("Invalid choice")

