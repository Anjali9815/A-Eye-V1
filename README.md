# 🌈 MultiTask Vision AI

<div align="center">

![Vision AI Banner](data/VisionAI_1.png)

**Empowering Everyone Through AI-Powered Visual Assistance**

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![React](https://img.shields.io/badge/react-18.2+-61DAFB.svg)](https://reactjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Gemini AI](https://img.shields.io/badge/Gemini-2.5%20Flash-4285F4.svg)](https://ai.google.dev/)

[Features](#-features) • [Demo](#-demo) • [Quick Start](#-quick-start) • [Documentation](#-documentation) • [Contributing](#-contributing)

</div>

---

## 🎯 Vision

**MultiTask Vision AI** is an inclusive, AI-powered platform designed to break down visual barriers and make the world more accessible. Built with cutting-edge multimodal AI technology, this platform provides intelligent visual assistance for people with Color Vision Deficiency (CVD) and anyone who needs help understanding visual information.

### 🌟 What Makes It Special?

- 🧠 **AI-Powered Intelligence** - Leverages Google's Gemini 2.5 Flash for advanced visual understanding
- ♿ **Accessibility First** - Specifically designed for colorblind users with real-time CVD simulations
- 🎤 **Audio Descriptions** - Converts visual analysis to natural speech for complete accessibility
- 🔐 **Secure & Private** - JWT authentication with Firebase storage for your data
- ⚡ **Real-Time Analysis** - Lightning-fast processing with optimized AI pipelines
- 🌐 **Modern Stack** - React + FastAPI architecture for seamless user experience

---

## ✨ Features

### 🎨 **Color Assistant**
Transform the way you understand colors! Perfect for colorblind users and color identification.

- **Intelligent Color Detection** - AI identifies colors with precise shade descriptions (e.g., "bright pink", "navy blue")
- **Dominant Color Analysis** - Extracts and ranks colors by percentage
- **CVD Simulations** - See what people with different types of colorblindness experience
- **Natural Language Descriptions** - "The shirt is bright pink with white text"
- **Audio Feedback** - Listen to color descriptions

**Supported CVD Types:**
- Protanopia/Protanomaly (Red deficiency)
- Deuteranopia/Deuteranomaly (Green deficiency - most common)
- Tritanopia/Tritanomaly (Blue deficiency)

### 📊 **Chart Analyzer**
Make data visualization accessible to everyone!

- **Automatic Chart Recognition** - Detects pie charts, bar charts, line graphs, and more
- **Colorblind-Friendly Analysis** - Describes data patterns without relying on color
- **Data Insights** - AI extracts key trends and percentages
- **Audio Descriptions** - Listen to chart summaries
- **Natural Explanations** - "Orange shows 35%, indicating the largest segment"

### 🚦 **Traffic Signal Detector**
Stay safe on the roads with instant traffic signal recognition!

- **Real-Time Signal Detection** - Identifies red, yellow, green lights
- **Action Guidance** - Clear instructions: "Stop", "Prepare to stop", "Go"
- **Safety Alerts** - Audio warnings for immediate action
- **High Accuracy** - Optimized for various lighting conditions

### 👔 **Outfit Buddy**
Your personal fashion assistant with weather-aware recommendations!

- **Smart Color Analysis** - Describes clothing colors and patterns
- **Weather Integration** - Checks current weather in your city
- **Outfit Recommendations** - AI suggests if outfit matches weather
- **Style Insights** - Tips for color coordination
- **Accessibility Features** - Perfect for colorblind users choosing outfits

### 🍎 **Food Freshness Analyzer**
Never guess about food freshness again!

- **Freshness Detection** - AI analyzes fruits, vegetables, meats, and more
- **Quality Assessment** - Identifies ripeness, spoilage, mold
- **Visual Indicators** - Describes color changes that indicate freshness
- **Safety Alerts** - Warns about potentially unsafe food
- **Detailed Descriptions** - "The banana is bright yellow, perfectly ripe"

---

## 🚀 Quick Start

### Prerequisites

```bash
# Required
- Python 3.12+
- Node.js 16+
- Gemini API Key (free from Google AI Studio)

# Optional
- Firebase Account (for data persistence)
- OpenWeatherMap API Key (for outfit weather features)
```

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/Anjali9815/MultiTaskVisionAI.git
cd MultiTaskVisionAI

# 2. Set up backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env and add your API keys

# 4. Start the backend server
cd api
python main_new.py

# 5. In a new terminal, set up frontend
cd frontend
npm install
npm run dev

# 🎉 Done! Open http://localhost:3000
```

### Environment Variables

Create a `.env` file in the root directory:

```env
# Required
GEMINI_API_KEY=your_gemini_api_key_here
JWT_SECRET_KEY=your_random_secret_key_here

# Optional
WEATHER_API_KEY=your_openweather_api_key
FIREBASE_PROJECT_ID=your_firebase_project
FIREBASE_PRIVATE_KEY=your_firebase_key
FIREBASE_CLIENT_EMAIL=your_firebase_email
```

---

## 💡 How It Works

### Architecture

```
┌─────────────────┐
│   React Frontend │  ← Beautiful, accessible UI
│   (Port 3000)   │
└────────┬────────┘
         │
         ↓
┌─────────────────┐
│  FastAPI Backend │  ← REST API + AI Processing
│   (Port 8000)   │
└────────┬────────┘
         │
         ├─────→ Gemini 2.5 Flash AI (Visual Analysis)
         ├─────→ Firebase (User Data & History)
         ├─────→ OpenWeatherMap (Weather Data)
         └─────→ gTTS (Text-to-Speech)
```

### Technology Stack

**Frontend:**
- ⚛️ React 18 - Modern UI framework
- ⚡ Vite - Lightning-fast build tool
- 🎨 Custom CSS - Responsive, accessible design
- 🔐 JWT Auth - Secure authentication
- 🔥 Firebase SDK - Real-time data sync

**Backend:**
- 🚀 FastAPI - High-performance Python API
- 🧠 Gemini 2.5 Flash - Google's multimodal AI
- 🔥 Firebase Admin - Server-side Firebase
- 🎤 gTTS - Google Text-to-Speech
- 🔒 PyJWT - Token-based auth
- 🖼️ OpenCV + Pillow - Image processing

---

## 🎬 Demo

### Screenshots

<details>
<summary>🏠 Home Dashboard</summary>

Clean, intuitive interface with easy navigation to all features.
</details>

<details>
<summary>🎨 Color Assistant in Action</summary>

Real-time color detection with CVD simulation side-by-side comparison.
</details>

<details>
<summary>📊 Chart Analysis</summary>

Automatic chart recognition with colorblind-accessible descriptions.
</details>

<details>
<summary>👔 Outfit Buddy with Weather</summary>

AI analyzes your outfit and compares it with current weather conditions.
</details>

---

## 📚 Documentation

### API Endpoints

#### Authentication
```bash
POST /api/auth/register  # Create new account
POST /api/auth/login     # Login & get token
GET  /api/auth/me        # Get user profile
```

#### Features
```bash
POST /api/colorshade/analyze   # Analyze colors
POST /api/charts/analyze       # Analyze charts
POST /api/traffic/analyze      # Detect traffic signals
POST /api/outfit/analyze       # Analyze outfit + weather
POST /api/food/analyze         # Check food freshness
```

### Frontend Routes
```
/                    # Home page
/services           # Services dashboard
/services/color     # Color Assistant
/services/charts    # Chart Analyzer
/services/traffic   # Traffic Signal Detector
/services/outfit    # Outfit Buddy
/services/food      # Food Analyzer
```

### Detailed Setup

For comprehensive setup instructions, see [SETUP.md](SETUP.md)

---

## 🏗️ Project Structure

```
MultiTaskVisionAI/
├── 📁 api/                    # Backend API
│   ├── main.py               # FastAPI application
│   └── requirements.txt      # Python dependencies
│
├── 📁 services/              # Service layer (business logic)
│   ├── base_service.py       # Base class with AI integration
│   ├── colorshade_service.py # Color analysis
│   ├── charts_service.py     # Chart analysis
│   ├── traffic_service.py    # Traffic signal detection
│   ├── outfit_service.py     # Outfit analysis
│   ├── food_service.py       # Food freshness
│   └── firebase_service.py   # Firebase operations
│
├── 📁 frontend/              # React frontend
│   ├── src/
│   │   ├── components/      # React components
│   │   ├── services/        # API client
│   │   ├── contexts/        # React contexts
│   │   └── pages/          # Page components
│   └── package.json
│
├── 📁 data/                  # Sample data & images
├── 📄 .env.example          # Environment template
├── 📄 requirements.txt      # Python dependencies
└── 📄 LICENSE              # MIT License
```

---

## 🤝 Contributing

We welcome contributions! Here's how you can help:

### Ways to Contribute

1. 🐛 **Report Bugs** - Found a bug? Open an issue
2. 💡 **Suggest Features** - Have an idea? We'd love to hear it
3. 📝 **Improve Docs** - Help make our documentation better
4. 🔧 **Submit PRs** - Code contributions are always welcome
5. 🌍 **Translations** - Help make this accessible in more languages

### Development Workflow

```bash
# 1. Fork the repository
# 2. Create a feature branch
git checkout -b feature/amazing-feature

# 3. Make your changes
# 4. Test thoroughly
python -m pytest  # Run tests

# 5. Commit with clear messages
git commit -m "Add amazing feature"

# 6. Push and create PR
git push origin feature/amazing-feature
```

---

## 🗺️ Roadmap

### Coming Soon
- [ ] 📱 Mobile apps (iOS & Android)
- [ ] 🌍 Multi-language support
- [ ] 🎥 Video analysis support
- [ ] 🤖 More AI models integration
- [ ] 📊 Analytics dashboard
- [ ] 🔌 Browser extension
- [ ] 🎯 Object detection
- [ ] 🗣️ Voice commands

### In Progress
- [x] ✅ Core features (Color, Chart, Traffic, Outfit, Food)
- [x] ✅ Firebase integration
- [x] ✅ Audio descriptions
- [x] ✅ CVD simulations

---

## 🙏 Acknowledgments

- **Google AI** - For Gemini 2.5 Flash API
- **Firebase** - For reliable backend services
- **OpenCV Community** - For image processing tools
- **FastAPI** - For the amazing Python framework
- **React Team** - For the frontend framework

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 📬 Contact

**Anjali Jha** - Creator & Maintainer

- GitHub: [@Anjali9815](https://github.com/Anjali9815)
- Project Link: [https://github.com/Anjali9815/MultiTaskVisionAI](https://github.com/Anjali9815/MultiTaskVisionAI)

---

<div align="center">

### ⭐ Star this repo if you find it helpful!

**Made with ❤️ for accessibility and inclusion**

</div>
