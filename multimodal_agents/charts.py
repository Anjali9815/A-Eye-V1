import cv2
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib import colors as mcolors
import google.generativeai as genai
import os
from dotenv import load_dotenv
import PIL.Image
import requests
from io import BytesIO
from pyttsx3 import init as tts_init
import threading

# Load environment variables
load_dotenv()

# Configure Gemini AI
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# Initialize text-to-speech
tts_engine = tts_init()
tts_engine.setProperty('rate', 140)

def speak_text(text):
    """Speak text in background thread"""
    def speak():
        tts_engine.say(text)
        tts_engine.runAndWait()
    thread = threading.Thread(target=speak)
    thread.start()
    return thread

# Colorblind-friendly color palettes for charts
CUSTOM_PALETTES = {
    'colorblind_safe': ['#000000', '#E69F00', '#56B4E9', '#009E73', '#F0E442', '#0072B2', '#D55E00', '#CC79A7'],
    'high_contrast': ['#000000', '#FFFFFF', '#FF0000', '#00FF00', '#0000FF', '#FFFF00', '#FF00FF', '#00FFFF'],
    'pattern_based': {
        'colors': ['#2E86AB', '#A23B72', '#F18F01', '#C73E1D', '#6A994E', '#F77F00'],
        'patterns': ['/', '\\', 'x', '+', '.', '-']
    }
}

def colorblind_safe_chart(ax, data, chart_type='bar'):
    """Convert chart to colorblind-friendly version using patterns/shapes/text"""
    colors = CUSTOM_PALETTES['colorblind_safe']
    patterns = ['///', '\\\\\\', 'xxx', '+++', '...', '---', '|||', '===']
    
    bars = ax.patches if hasattr(ax, 'patches') else []
    for idx, bar in enumerate(bars):
        bar.set_facecolor(colors[idx % len(colors)])
        bar.set_hatch(patterns[idx % len(patterns)])
        bar.set_edgecolor('black')
        bar.set_linewidth(1.5)
    
    # Add text labels on bars
    if chart_type == 'bar':
        for idx, (bar, value) in enumerate(zip(bars, data)):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{value}',
                   ha='center', va='bottom', fontsize=10, fontweight='bold')

def analyze_chart_with_ai(image_path):
    """Use AI to analyze and describe charts for colorblind professionals"""
    if not GEMINI_API_KEY:
        print("AI not available - please check your API key")
        return None
    
    try:
        # Load image
        frame = cv2.imread(image_path)
        if frame is None:
            print(f"Could not load image: {image_path}")
            return None
        
        # Convert to PIL Image
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil_image = PIL.Image.fromarray(frame_rgb)
        
        prompt = """
        You are a professional data analyst helping a colorblind person understand this chart/graph.
        
        Provide a detailed analysis including:
        1. Chart type (bar, line, pie, scatter, heatmap, etc.)
        2. What each element represents (series, categories, data points)
        3. Key trends, patterns, and insights
        4. Specific data values or ranges where visible
        5. Any anomalies or outliers
        6. Professional implications (what does this mean for business/analysis)
        
        Be specific about:
        - Which data series has the highest/lowest values
        - Trends (increasing, decreasing, stable)
        - Comparisons between different elements
        - Any labels, titles, or axes information
        - Practical insights for decision-making
        
        Keep your response concise but comprehensive (3-5 sentences).
        """
        
        model = genai.GenerativeModel('gemini-2.5-flash')
        response = model.generate_content([pil_image, prompt])
        return response.text
    except Exception as e:
        print(f"AI analysis error: {e}")
        return None

def detect_chart_type(frame):
    """Basic chart type detection"""
    # Convert to grayscale
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Detect vertical bars (bar chart)
    vertical_lines = cv2.HoughLinesP(gray, 1, np.pi/180, threshold=50, 
                                     minLineLength=50, maxLineGap=10)
    if vertical_lines is not None:
        return "possible_bar_chart"
    
    # Detect circles (pie chart)
    circles = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, 1, 20,
                               param1=50, param2=30, minRadius=5, maxRadius=200)
    if circles is not None:
        return "possible_pie_chart"
    
    return "unknown"

def create_colorblind_comparison(chart_data, chart_type='bar', title="Chart Analysis"):
    """Create side-by-side comparison of normal vs colorblind-friendly charts"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
    
    # Normal chart
    if chart_type == 'bar':
        ax1.bar(range(len(chart_data)), chart_data)
    elif chart_type == 'line':
        ax1.plot(range(len(chart_data)), chart_data, marker='o')
    ax1.set_title(f'{title} - Normal View')
    ax1.set_xlabel('Categories')
    ax1.set_ylabel('Values')
    
    # Colorblind-safe chart
    colorblind_safe_chart(ax2, chart_data, chart_type)
    if chart_type == 'bar':
        ax2.bar(range(len(chart_data)), chart_data)
    elif chart_type == 'line':
        ax2.plot(range(len(chart_data)), chart_data, marker='o')
    ax2.set_title(f'{title} - Colorblind-Safe View')
    ax2.set_xlabel('Categories')
    ax2.set_ylabel('Values')
    
    plt.tight_layout()
    plt.show()

def add_patterns_to_chart(image_path, output_path):
    """Add patterns to existing chart to make it colorblind-friendly"""
    frame = cv2.imread(image_path)
    if frame is None:
        print(f"Could not load: {image_path}")
        return
    
    # Simple pattern addition (conceptual - would need more sophisticated approach)
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Detect different color regions and add patterns
    # This is simplified - in practice would need segmentation
    _, binary = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY)
    
    # Combine with diagonal lines for pattern
    h, w = binary.shape
    pattern = np.zeros_like(binary)
    for i in range(0, h, 10):
        cv2.line(pattern, (0, i), (w, i+20), 255, 1)
    
    result = cv2.bitwise_or(binary, pattern)
    
    cv2.imwrite(output_path, result)
    print(f"Pattern-added chart saved to: {output_path}")

def analyze_professional_chart(image_path):
    """Complete professional chart analysis for colorblind users"""
    print("="*70)
    print("PROFESSIONAL CHART ANALYSIS FOR COLORBLIND USERS")
    print("="*70)
    
    frame = cv2.imread(image_path)
    if frame is None:
        print(f"Could not load image: {image_path}")
        return
    
    print("\n1. CHART TYPE DETECTION")
    print("-" * 70)
    chart_type = detect_chart_type(frame)
    print(f"Detected: {chart_type}")
    
    print("\n2. AI-POWERED CHART ANALYSIS")
    print("-" * 70)
    ai_analysis = analyze_chart_with_ai(image_path)
    if ai_analysis:
        print(f"\n{ai_analysis}\n")
    else:
        print("AI analysis not available")
    
    print("\n3. COLORBLIND ACCESSIBILITY SUGGESTIONS")
    print("-" * 70)
    print("✓ Use patterns (stripes, dots, cross-hatch) instead of only color")
    print("✓ Add text labels with values on all elements")
    print("✓ Use colorblind-safe palettes")
    print("✓ Provide high contrast between elements")
    print("✓ Use shapes/symbols in addition to color")
    print("✓ Include legends with descriptions")
    
    print("\n4. PROFESSIONAL IMPLICATIONS")
    print("-" * 70)
    print("This chart analysis helps colorblind professionals:")
    print("  • Understand business metrics and KPIs")
    print("  • Analyze financial data and trends")
    print("  • Interpret engineering and scientific data")
    print("  • Make data-driven decisions")
    print("  • Present findings to stakeholders")
    
    # Display the chart
    cv2.imshow("Original Chart", frame)
    
    # Create colorblind comparison versions
    print("\nGenerating colorblind-friendly versions...")
    
    # Protanopia version
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    # Apply colorblind simulation
    transform = np.array([[0.56667, 0.43333, 0.0],
                         [0.55833, 0.44167, 0.0],
                         [0.0, 0.24167, 0.75833]])
    
    shape = rgb.shape
    flat = rgb.reshape(-1, 3).astype(float)
    converted = (flat @ transform.T).clip(0, 255).astype(np.uint8)
    result = converted.reshape(shape)
    colorblind_frame = cv2.cvtColor(result, cv2.COLOR_RGB2BGR)
    
    # Show colorblind comparison
    comparison = np.hstack([frame, colorblind_frame])
    cv2.putText(comparison, "Original (Left) vs Protanopia View (Right)", 
               (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    cv2.imshow("Normal vs Colorblind View", comparison)
    
    print("\nPress any key to close...")
    cv2.waitKey(0)
    cv2.destroyAllWindows()
    
    # Offer audio output
    if ai_analysis:
        print("\nWould you like to hear the analysis? (y/n): ", end='')
        choice = input().lower()
        if choice == 'y':
            speak_text(ai_analysis)
            print("Audio output started...")

def create_colorblind_safe_demo_charts():
    """Create example professional charts that are colorblind-safe"""
    print("\nCreating colorblind-safe professional charts...")
    
    # Example 1: Sales Performance
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
    
    # Chart 1: Bar Chart - Sales by Quarter
    sales_data = [45000, 52000, 48000, 61000]
    colors_safe = CUSTOM_PALETTES['colorblind_safe'][:4]
    patterns = ['///', '\\\\\\', 'xxx', '+++']
    
    bars1 = ax1.bar(['Q1', 'Q2', 'Q3', 'Q4'], sales_data, color=colors_safe)
    for bar, pattern in zip(bars1, patterns):
        bar.set_hatch(pattern)
        bar.set_edgecolor('black')
        bar.set_linewidth(1.5)
    
    ax1.set_title('Sales Performance (Colorblind-Safe)', fontsize=14, fontweight='bold')
    ax1.set_ylabel('Sales ($)', fontsize=12)
    for i, v in enumerate(sales_data):
        ax1.text(i, v + 1000, f'${v:,}', ha='center', va='bottom', fontweight='bold')
    
    # Chart 2: Line Chart - Monthly Trends
    months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun']
    revenue = [12000, 15000, 18000, 17000, 20000, 22000]
    ax2.plot(months, revenue, marker='o', markerfacecolor='black', 
             linewidth=2, markersize=8)
    ax2.set_title('Revenue Trend (Colorblind-Safe)', fontsize=14, fontweight='bold')
    ax2.set_ylabel('Revenue ($)', fontsize=12)
    ax2.grid(True, alpha=0.3)
    for i, v in enumerate(revenue):
        ax2.text(i, v + 1000, f'${v:,}', ha='center', va='bottom', fontsize=9)
    
    # Chart 3: Pie Chart with Patterns
    departments = ['Sales', 'Marketing', 'Operations', 'R&D']
    budget = [35, 25, 20, 20]
    colors = CUSTOM_PALETTES['colorblind_safe'][:4]
    
    wedges, texts = ax3.pie(budget, labels=departments, colors=colors, 
                            autopct='%1.1f%%', startangle=90)
    for wedge in wedges:
        wedge.set_edgecolor('black')
        wedge.set_linewidth(2)
    
    ax3.set_title('Budget Allocation (Colorblind-Safe)', fontsize=14, fontweight='bold')
    
    # Chart 4: Comparative Stacked Bar
    categories = ['Q1', 'Q2', 'Q3', 'Q4']
    product_a = [12000, 15000, 14000, 16000]
    product_b = [8000, 11000, 12000, 14000]
    
    x = np.arange(len(categories))
    width = 0.35
    
    bars_a = ax4.bar(x - width/2, product_a, width, label='Product A', 
                    color=colors_safe[0], hatch='///', edgecolor='black')
    bars_b = ax4.bar(x + width/2, product_b, width, label='Product B',
                    color=colors_safe[1], hatch='\\\\\\', edgecolor='black')
    
    ax4.set_xlabel('Quarter', fontsize=12)
    ax4.set_ylabel('Sales ($)', fontsize=12)
    ax4.set_title('Product Comparison (Colorblind-Safe)', fontsize=14, fontweight='bold')
    ax4.set_xticks(x)
    ax4.set_xticklabels(categories)
    ax4.legend()
    
    # Add value labels
    for bars in [bars_a, bars_b]:
        for bar in bars:
            height = bar.get_height()
            ax4.text(bar.get_x() + bar.get_width()/2., height,
                   f'${int(height):,}', ha='center', va='bottom', fontsize=8, fontweight='bold')
    
    plt.suptitle('Professional Colorblind-Safe Chart Examples', 
                 fontsize=18, fontweight='bold', y=0.995)
    plt.tight_layout()
    
    # Save the figure
    output_path = "colorblind_safe_charts_demo.png"
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"\nColorblind-safe charts saved to: {output_path}")
    plt.show()

if __name__ == "__main__":
    print("="*70)
    print("PROFESSIONAL CHART ANALYSIS FOR COLORBLIND USERS")
    print("="*70)
    print("\nThis tool helps colorblind professionals understand:")
    print("  • Business charts and KPIs")
    print("  • Financial data visualizations")
    print("  • Scientific and engineering graphs")
    print("  • Statistical analyses")
    print("  • Industry reports and dashboards")
    print("\n" + "="*70)
    print("\nChoose an option:")
    print("1. Analyze existing chart/image")
    print("2. Create colorblind-safe demo charts")
    print("3. View colorblind comparison for a chart")
    
    choice = input("\nEnter choice (1/2/3): ").strip()
    
    if choice == "1":
        image_path = input("Enter chart image path: ").strip().strip('"').strip("'")
        analyze_professional_chart(image_path)
    elif choice == "2":
        create_colorblind_safe_demo_charts()
    elif choice == "3":
        image_path = input("Enter chart image path: ").strip().strip('"').strip("'")
        analyze_professional_chart(image_path)
    else:
        print("Invalid choice")

