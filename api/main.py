"""
FastAPI application for CVD assistance app.
Provides endpoints for outfit, charts, traffic, food, and color analysis.
"""
from fastapi import FastAPI, HTTPException, Depends, File, UploadFile, Form, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, EmailStr
from typing import Optional, List
import jwt
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError, DecodeError
import os
from datetime import datetime, timedelta
import cv2
import numpy as np
from PIL import Image
import sys
import base64
import time
from passlib.context import CryptContext

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import services
from services.outfit_service import OutfitService
from services.charts_service import ChartsService
from services.traffic_service import TrafficService
from services.food_service import FoodService
from services.colorshade_service import ColorShadeService

# Initialize FastAPI app
app = FastAPI(
    title="CVD Assistance API",
    description="API endpoints for color vision deficiency assistance",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT Configuration
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-in-production")  # In production, use a secure env variable
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440  # 24 hours

# Initialize services (singleton pattern)
outfit_service = OutfitService()
charts_service = ChartsService()
traffic_service = TrafficService()
food_service = FoodService()
colorshade_service = ColorShadeService()

# Import Firebase service (optional)
try:
    from services.firebase_service import FirebaseService
    firebase_service = FirebaseService()
    USE_FIREBASE = firebase_service.firebase_available
except ImportError:
    USE_FIREBASE = False
    firebase_service = None
    print("ℹ Firebase service not available. Install with: pip install firebase-admin")

# In-memory user database (fallback if Firebase not available)
users_db = {
    "admin": {
        "username": "admin",
        "hashed_password": pwd_context.hash("admin123"),
        "email": "admin@example.com",
        "cvd_type": "normal",
        "role": "admin"
    }
}

# ---------- Request/Response Models ----------

class UserLogin(BaseModel):
    username: str
    password: str

class UserRegister(BaseModel):
    username: str
    password: str
    email: EmailStr
    cvd_type: Optional[str] = "normal"

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int

class UserProfile(BaseModel):
    username: str
    email: str
    cvd_type: str
    role: str = "user"

class StandardResponse(BaseModel):
    success: bool
    ai_available: bool
    message: str
    analysis: dict
    cvd_type_used: Optional[str] = None
    timing: dict
    errors: List[str] = []

# ---------- Authentication Functions ----------

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Verify JWT token using HTTP Bearer"""
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")
        
        # Check if user exists (Firebase or in-memory)
        if USE_FIREBASE and firebase_service:
            user = firebase_service.get_user(username)
            if not user:
                raise HTTPException(status_code=401, detail="User not found")
        else:
            if username not in users_db:
                raise HTTPException(status_code=401, detail="User not found")

        return username

    except ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except (InvalidTokenError, DecodeError):
        raise HTTPException(status_code=401, detail="Invalid token")

def get_current_user(username: str = Depends(verify_token)) -> dict:
    """Get current user from database"""
    if USE_FIREBASE and firebase_service:
        user = firebase_service.get_user(username)
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    else:
        if username not in users_db:
            raise HTTPException(status_code=401, detail="User not found")
        return users_db[username]

# ---------- Helper Functions ----------

def decode_image(file: UploadFile) -> np.ndarray:
    """Convert uploaded file to OpenCV image"""
    contents = file.file.read()
    nparr = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        raise HTTPException(status_code=400, detail="Invalid image file")
    return img

def encode_image_to_base64(img: np.ndarray) -> str:
    """Convert OpenCV image to base64 string"""
    _, buffer = cv2.imencode('.jpg', img)
    img_base64 = base64.b64encode(buffer).decode('utf-8')
    return img_base64


############################# INPUT TRANSFORMATION FUNCTIONS #############################
import tempfile

def decode_video_to_tempfile(file: UploadFile) -> str:
    """Save uploaded video to a temporary file and return its path."""
    suffix = os.path.splitext(file.filename or "")[-1] or ".mp4"
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    contents = file.file.read()
    tmp.write(contents)
    tmp.flush()
    tmp.close()
    return tmp.name

def sample_video_frames(video_path: str, max_samples: int = 5, sample_every_n_frames: int = 30):
    """
    Yield sampled frames from a video using OpenCV.
    - max_samples: maximum number of frames to sample
    - sample_every_n_frames: interval in frames between samples
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise HTTPException(status_code=400, detail="Unable to open uploaded video")

    frames = []
    frame_idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if frame is None:
            continue
        if frame_idx % sample_every_n_frames == 0:
            frames.append(frame)
            if len(frames) >= max_samples:
                break
        frame_idx += 1

    cap.release()
    if not frames:
        raise HTTPException(status_code=400, detail="No readable frames in video")
    return frames



# ---------- Authentication Endpoints ----------

@app.post("/api/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(user: UserRegister):
    """Register a new user"""
    # Check if user exists (Firebase or in-memory)
    if USE_FIREBASE and firebase_service:
        if firebase_service.user_exists(user.username):
            raise HTTPException(status_code=400, detail="Username already exists")
    elif user.username in users_db:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    # Hash password
    hashed_password = pwd_context.hash(user.password)
    
    # Validate CVD type
    valid_cvd_types = ['protanopia', 'protanomaly', 'deuteranopia', 'deuteranomaly', 
                      'tritanopia', 'tritanomaly', 'normal']
    cvd_type = user.cvd_type if user.cvd_type in valid_cvd_types else 'normal'
    
    # Store user
    user_data = {
        "username": user.username,
        "hashed_password": hashed_password,
        "email": user.email,
        "cvd_type": cvd_type,
        "role": "user"
    }
    
    if USE_FIREBASE and firebase_service:
        # Store in Firebase
        if not firebase_service.create_user(user.username, user.email, hashed_password, cvd_type):
            raise HTTPException(status_code=500, detail="Failed to create user in database")
    else:
        # Store in memory
        users_db[user.username] = user_data
    
    # Create token
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }

@app.post("/api/auth/login", response_model=TokenResponse)
async def login(user: UserLogin):
    """Login and get access token"""
    # Get user from Firebase or in-memory
    if USE_FIREBASE and firebase_service:
        db_user = firebase_service.get_user(user.username)
        if not db_user:
            raise HTTPException(status_code=401, detail="Invalid username or password")
    else:
        if user.username not in users_db:
            raise HTTPException(status_code=401, detail="Invalid username or password")
        db_user = users_db[user.username]
    
    if not pwd_context.verify(user.password, db_user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }

@app.get("/api/auth/me", response_model=UserProfile)
async def get_current_user_profile(current_user: dict = Depends(get_current_user)):
    """Get current user information"""
    return {
        "username": current_user["username"],
        "email": current_user["email"],
        "cvd_type": current_user["cvd_type"],
        "role": current_user.get("role", "user")
    }

@app.put("/api/auth/profile", response_model=UserProfile)
async def update_user_profile(
    email: Optional[str] = None,
    cvd_type: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Update user profile"""
    username = current_user["username"]
    
    if username not in users_db:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Update fields if provided
    if email:
        users_db[username]["email"] = email
    if cvd_type:
        users_db[username]["cvd_type"] = cvd_type
    
    return {
        "username": users_db[username]["username"],
        "email": users_db[username]["email"],
        "cvd_type": users_db[username]["cvd_type"],
        "role": users_db[username].get("role", "user")
    }

# ---------- Feature Endpoints ----------

# @app.post("/api/outfit/analyze", response_model=StandardResponse)
# async def analyze_outfit(
#     file: UploadFile = File(...),
#     city: Optional[str] = Form(None),
#     current_user: dict = Depends(get_current_user)
# ):
#     """Analyze outfit with weather context"""
#     try:
#         print("***********************")
#         frame = decode_image(file)
#         cvd_type = current_user.get("cvd_type")
#         print(frame.shape)
#         print(cvd_type)
#         result = outfit_service.analyze_outfit(frame, city=city, cvd_type=cvd_type)
#         return result
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=f"Error analyzing outfit: {str(e)}")


@app.post("/api/outfit/analyze", response_model=StandardResponse)
async def analyze_outfit(
    mode: str = Form("image"),                 # "image" | "video" | "camera" | "realtime"
    file: Optional[UploadFile] = File(None),   # leave unset for camera/realtime
    city: Optional[str] = Form(None),
    duration_seconds: Optional[float] = Form(10.0),    # realtime
    interval_seconds: Optional[float] = Form(5.0),     # realtime
    max_samples: Optional[int] = Form(5),              # video
    sample_every_n_frames: Optional[int] = Form(30),   # video
    current_user: dict = Depends(get_current_user)):
    """
    Analyze outfit with weather context.
    Supports modes:
      - image: analyze a single uploaded image
      - video: analyze an uploaded video by sampling a few frames
      - camera: capture one frame from the server webcam and analyze
      - realtime: capture from webcam for a short duration, analyze every few seconds
    """
    try:
        cvd_type = current_user.get("cvd_type")

        # ---- IMAGE MODE (existing behavior) ----
        if mode == "image":
            if file is None:
                raise HTTPException(status_code=400, detail="Image file is required for mode=image")
            frame = decode_image(file)
            result = outfit_service.analyze_outfit(frame, cvd_type=cvd_type)
            # Save to Firebase
            if result.get('success'):
                outfit_service.save_to_firebase(current_user['username'], result)
            return result

        # ---- VIDEO MODE (upload video, sample frames) ----
        elif mode == "video":
            if file is None:
                raise HTTPException(status_code=400, detail="Video file is required for mode=video")

            video_path = decode_video_to_tempfile(file)
            frames = sample_video_frames(
                video_path,
                max_samples=max_samples or 5,
                sample_every_n_frames=sample_every_n_frames or 30,
            )

            analyses = []
            for f in frames:
                analyses.append(outfit_service.analyze_outfit(f, city=city, cvd_type=cvd_type))

            # Combine results: prefer the last analysis; also return summaries from samples
            final = analyses[-1]
            final["analysis"]["samples"] = [
                {
                    "index": i,
                    "dominant_color_bgr": a["analysis"]["dominant_color_bgr"],
                    "weather": a["analysis"]["weather"],
                    "outfit_description": a["analysis"]["outfit_description"],
                }
                for i, a in enumerate(analyses)
            ]
            final["message"] = f"Video analyzed with {len(analyses)} sampled frames"
            return final

        # ---- CAMERA MODE (capture one frame) ----
        elif mode == "camera":
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                raise HTTPException(status_code=500, detail="Camera not available on server")
            ok, frame = cap.read()
            cap.release()
            if not ok or frame is None:
                raise HTTPException(status_code=500, detail="Failed to capture frame from camera")
            return outfit_service.analyze_outfit(frame, city=city, cvd_type=cvd_type)

        # ---- REALTIME MODE (capture for duration, analyze every interval) ----
        elif mode == "realtime":
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                raise HTTPException(status_code=500, detail="Camera not available on server")

            start = time.time()
            last = 0.0
            analyses = []
            try:
                while True:
                    ok, frame = cap.read()
                    if not ok or frame is None:
                        break
                    now = time.time()
                    if (now - last) >= (interval_seconds or 5.0):
                        analyses.append(outfit_service.analyze_outfit(frame, city=city, cvd_type=cvd_type))
                        last = now
                    if (now - start) >= (duration_seconds or 10.0):
                        break
            finally:
                cap.release()

            if not analyses:
                raise HTTPException(status_code=500, detail="No frames analyzed in realtime mode")

            # Return the most recent analysis and include all snapshots
            final = analyses[-1]
            final["analysis"]["snapshots"] = [
                {
                    "timestamp_index": i,
                    "dominant_color_bgr": a["analysis"]["dominant_color_bgr"],
                    "weather": a["analysis"]["weather"],
                    "outfit_description": a["analysis"]["outfit_description"],
                }
                for i, a in enumerate(analyses)
            ]
            final["message"] = f"Realtime camera analyzed for ~{duration_seconds}s with interval ~{interval_seconds}s"
            return final

        else:
            raise HTTPException(status_code=400, detail="Invalid mode. Use 'image', 'video', 'camera', or 'realtime'.")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error analyzing outfit: {str(e)}")



@app.post("/api/charts/analyze", response_model=StandardResponse)
async def analyze_chart(
    mode: str = Form("image"),
    file: Optional[UploadFile] = File(None),
    duration_seconds: Optional[float] = Form(10.0),
    interval_seconds: Optional[float] = Form(5.0),
    max_samples: Optional[int] = Form(5),
    sample_every_n_frames: Optional[int] = Form(30),
    current_user: dict = Depends(get_current_user)
):
    """Analyze chart/graph for colorblind professionals"""
    try:
        cvd_type = current_user.get("cvd_type")

        if mode == "image":
            if file is None:
                raise HTTPException(status_code=400, detail="Image file is required for mode=image")
            frame = decode_image(file)
            result = charts_service.analyze_chart(frame, cvd_type=cvd_type)
            # Save to Firebase
            if result.get('success'):
                charts_service.save_to_firebase(current_user['username'], result)
            return result
        elif mode == "video":
            if file is None:
                raise HTTPException(status_code=400, detail="Video file is required for mode=video")
            video_path = decode_video_to_tempfile(file)
            frames = sample_video_frames(video_path, max_samples=max_samples or 5, sample_every_n_frames=sample_every_n_frames or 30)
            analyses = [charts_service.analyze_chart(f, cvd_type=cvd_type) for f in frames]
            final = analyses[-1]
            final["analysis"]["samples"] = [{"index": i, "ai_description": a["analysis"].get("ai_description", "")} for i, a in enumerate(analyses)]
            final["message"] = f"Video analyzed with {len(analyses)} sampled frames"
            return final
        elif mode == "camera":
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                raise HTTPException(status_code=500, detail="Camera not available on server")
            ok, frame = cap.read()
            cap.release()
            if not ok or frame is None:
                raise HTTPException(status_code=500, detail="Failed to capture frame from camera")
            return charts_service.analyze_chart(frame, cvd_type=cvd_type)
        elif mode == "realtime":
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                raise HTTPException(status_code=500, detail="Camera not available on server")
            start = time.time()
            last = 0.0
            analyses = []
            try:
                while True:
                    ok, frame = cap.read()
                    if not ok or frame is None:
                        break
                    now = time.time()
                    if (now - last) >= (interval_seconds or 5.0):
                        analyses.append(charts_service.analyze_chart(frame, cvd_type=cvd_type))
                        last = now
                    if (now - start) >= (duration_seconds or 10.0):
                        break
            finally:
                cap.release()
            if not analyses:
                raise HTTPException(status_code=500, detail="No frames analyzed in realtime mode")
            final = analyses[-1]
            final["analysis"]["snapshots"] = [{"timestamp_index": i, "ai_description": a["analysis"].get("ai_description", "")} for i, a in enumerate(analyses)]
            final["message"] = f"Realtime camera analyzed for ~{duration_seconds}s with interval ~{interval_seconds}s"
            return final
        else:
            raise HTTPException(status_code=400, detail="Invalid mode. Use 'image', 'video', 'camera', or 'realtime'.")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error analyzing chart: {str(e)}")

@app.post("/api/traffic/analyze", response_model=StandardResponse)
async def analyze_traffic(
    mode: str = Form("image"),
    file: Optional[UploadFile] = File(None),
    duration_seconds: Optional[float] = Form(10.0),
    interval_seconds: Optional[float] = Form(5.0),
    max_samples: Optional[int] = Form(5),
    sample_every_n_frames: Optional[int] = Form(30),
    current_user: dict = Depends(get_current_user)
):
    """Analyze traffic signals and signs for colorblind drivers"""
    try:
        cvd_type = current_user.get("cvd_type")

        if mode == "image":
            if file is None:
                raise HTTPException(status_code=400, detail="Image file is required for mode=image")
            frame = decode_image(file)
            result = traffic_service.analyze_traffic(frame, cvd_type=cvd_type)
            # Save to Firebase
            if result.get('success'):
                traffic_service.save_to_firebase(current_user['username'], result)
            return result
        elif mode == "video":
            if file is None:
                raise HTTPException(status_code=400, detail="Video file is required for mode=video")
            video_path = decode_video_to_tempfile(file)
            frames = sample_video_frames(video_path, max_samples=max_samples or 5, sample_every_n_frames=sample_every_n_frames or 30)
            analyses = [traffic_service.analyze_traffic(f, cvd_type=cvd_type) for f in frames]
            final = analyses[-1]
            final["analysis"]["samples"] = [{"index": i, "traffic_light": a["analysis"].get("traffic_light"), "signs": a["analysis"].get("signs", [])} for i, a in enumerate(analyses)]
            final["message"] = f"Video analyzed with {len(analyses)} sampled frames"
            return final
        elif mode == "camera":
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                raise HTTPException(status_code=500, detail="Camera not available on server")
            ok, frame = cap.read()
            cap.release()
            if not ok or frame is None:
                raise HTTPException(status_code=500, detail="Failed to capture frame from camera")
            return traffic_service.analyze_traffic(frame, cvd_type=cvd_type)
        elif mode == "realtime":
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                raise HTTPException(status_code=500, detail="Camera not available on server")
            start = time.time()
            last = 0.0
            analyses = []
            try:
                while True:
                    ok, frame = cap.read()
                    if not ok or frame is None:
                        break
                    now = time.time()
                    if (now - last) >= (interval_seconds or 5.0):
                        analyses.append(traffic_service.analyze_traffic(frame, cvd_type=cvd_type))
                        last = now
                    if (now - start) >= (duration_seconds or 10.0):
                        break
            finally:
                cap.release()
            if not analyses:
                raise HTTPException(status_code=500, detail="No frames analyzed in realtime mode")
            final = analyses[-1]
            final["analysis"]["snapshots"] = [{"timestamp_index": i, "traffic_light": a["analysis"].get("traffic_light"), "signs": a["analysis"].get("signs", [])} for i, a in enumerate(analyses)]
            final["message"] = f"Realtime camera analyzed for ~{duration_seconds}s with interval ~{interval_seconds}s"
            return final
        else:
            raise HTTPException(status_code=400, detail="Invalid mode. Use 'image', 'video', 'camera', or 'realtime'.")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error analyzing traffic: {str(e)}")

@app.post("/api/food/analyze", response_model=StandardResponse)
async def analyze_food(
    mode: str = Form("image"),
    file: Optional[UploadFile] = File(None),
    item_type: str = Form("generic"),
    duration_seconds: Optional[float] = Form(10.0),
    interval_seconds: Optional[float] = Form(5.0),
    max_samples: Optional[int] = Form(5),
    sample_every_n_frames: Optional[int] = Form(30),
    current_user: dict = Depends(get_current_user)
):
    """Analyze food freshness and safety for colorblind users"""
    try:
        cvd_type = current_user.get("cvd_type")

        if mode == "image":
            if file is None:
                raise HTTPException(status_code=400, detail="Image file is required for mode=image")
            frame = decode_image(file)
            result = food_service.analyze_food(frame, item_type=item_type, cvd_type=cvd_type)
            # Save to Firebase
            if result.get('success'):
                food_service.save_to_firebase(current_user['username'], result)
            return result
        elif mode == "video":
            if file is None:
                raise HTTPException(status_code=400, detail="Video file is required for mode=video")
            video_path = decode_video_to_tempfile(file)
            frames = sample_video_frames(video_path, max_samples=max_samples or 5, sample_every_n_frames=sample_every_n_frames or 30)
            analyses = [food_service.analyze_food(f, item_type=item_type, cvd_type=cvd_type) for f in frames]
            final = analyses[-1]
            final["analysis"]["samples"] = [{"index": i, "safety_status": a["analysis"].get("safety_status"), "rule_based_assessment": a["analysis"].get("rule_based_assessment", "")} for i, a in enumerate(analyses)]
            final["message"] = f"Video analyzed with {len(analyses)} sampled frames"
            return final
        elif mode == "camera":
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                raise HTTPException(status_code=500, detail="Camera not available on server")
            ok, frame = cap.read()
            cap.release()
            if not ok or frame is None:
                raise HTTPException(status_code=500, detail="Failed to capture frame from camera")
            return food_service.analyze_food(frame, item_type=item_type, cvd_type=cvd_type)
        elif mode == "realtime":
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                raise HTTPException(status_code=500, detail="Camera not available on server")
            start = time.time()
            last = 0.0
            analyses = []
            try:
                while True:
                    ok, frame = cap.read()
                    if not ok or frame is None:
                        break
                    now = time.time()
                    if (now - last) >= (interval_seconds or 5.0):
                        analyses.append(food_service.analyze_food(frame, item_type=item_type, cvd_type=cvd_type))
                        last = now
                    if (now - start) >= (duration_seconds or 10.0):
                        break
            finally:
                cap.release()
            if not analyses:
                raise HTTPException(status_code=500, detail="No frames analyzed in realtime mode")
            final = analyses[-1]
            final["analysis"]["snapshots"] = [{"timestamp_index": i, "safety_status": a["analysis"].get("safety_status"), "rule_based_assessment": a["analysis"].get("rule_based_assessment", "")} for i, a in enumerate(analyses)]
            final["message"] = f"Realtime camera analyzed for ~{duration_seconds}s with interval ~{interval_seconds}s"
            return final
        else:
            raise HTTPException(status_code=400, detail="Invalid mode. Use 'image', 'video', 'camera', or 'realtime'.")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error analyzing food: {str(e)}")

@app.post("/api/colorshade/analyze", response_model=StandardResponse)
async def analyze_colorshade(
    mode: str = Form("image"),
    file: Optional[UploadFile] = File(None),
    duration_seconds: Optional[float] = Form(10.0),
    interval_seconds: Optional[float] = Form(5.0),
    max_samples: Optional[int] = Form(5),
    sample_every_n_frames: Optional[int] = Form(30),
    current_user: dict = Depends(get_current_user)
):
    """Analyze color shade for colorblind users"""
    try:
        cvd_type = current_user.get("cvd_type")

        if mode == "image":
            if file is None:
                raise HTTPException(status_code=400, detail="Image file is required for mode=image")
            frame = decode_image(file)
            result = colorshade_service.analyze_colors(frame, cvd_type=cvd_type)
            # Save to Firebase
            if result.get('success'):
                colorshade_service.save_to_firebase(current_user['username'], result)
            return result
        elif mode == "video":
            if file is None:
                raise HTTPException(status_code=400, detail="Video file is required for mode=video")
            video_path = decode_video_to_tempfile(file)
            frames = sample_video_frames(video_path, max_samples=max_samples or 5, sample_every_n_frames=sample_every_n_frames or 30)
            analyses = [colorshade_service.analyze_colors(f, cvd_type=cvd_type) for f in frames]
            final = analyses[-1]
            final["analysis"]["samples"] = [{"index": i, "colors": a["analysis"].get("colors", []), "ai_description": a["analysis"].get("ai_description", "")} for i, a in enumerate(analyses)]
            final["message"] = f"Video analyzed with {len(analyses)} sampled frames"
            return final
        elif mode == "camera":
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                raise HTTPException(status_code=500, detail="Camera not available on server")
            ok, frame = cap.read()
            cap.release()
            if not ok or frame is None:
                raise HTTPException(status_code=500, detail="Failed to capture frame from camera")
            return colorshade_service.analyze_colors(frame, cvd_type=cvd_type)
        elif mode == "realtime":
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                raise HTTPException(status_code=500, detail="Camera not available on server")
            start = time.time()
            last = 0.0
            analyses = []
            try:
                while True:
                    ok, frame = cap.read()
                    if not ok or frame is None:
                        break
                    now = time.time()
                    if (now - last) >= (interval_seconds or 5.0):
                        analyses.append(colorshade_service.analyze_colors(frame, cvd_type=cvd_type))
                        last = now
                    if (now - start) >= (duration_seconds or 10.0):
                        break
            finally:
                cap.release()
            if not analyses:
                raise HTTPException(status_code=500, detail="No frames analyzed in realtime mode")
            final = analyses[-1]
            final["analysis"]["snapshots"] = [{"timestamp_index": i, "colors": a["analysis"].get("colors", []), "ai_description": a["analysis"].get("ai_description", "")} for i, a in enumerate(analyses)]
            final["message"] = f"Realtime camera analyzed for ~{duration_seconds}s with interval ~{interval_seconds}s"
            return final
        else:
            raise HTTPException(status_code=400, detail="Invalid mode. Use 'image', 'video', 'camera', or 'realtime'.")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error analyzing colors: {str(e)}")

@app.post("/api/colorshade/simulate")
async def simulate_colorblind(
    file: UploadFile = File(...),
    cvd_type: str = Form("protanopia"),
    current_user: dict = Depends(get_current_user)
):
    """Simulate colorblind view of image"""
    try:
        frame = decode_image(file)
        simulated = colorshade_service.simulate_colorblind(frame, cvd_type=cvd_type)
        
        return {
            "success": True,
            "original_base64": encode_image_to_base64(frame),
            "simulated_base64": encode_image_to_base64(simulated),
            "cvd_type": cvd_type
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error simulating colorblind view: {str(e)}")

# ---------- Health Check ----------

@app.get("/")
async def root():
    """API health check"""
    return {
        "status": "healthy",
        "service": "CVD Assistance API",
        "version": "1.0.0",
        "endpoints": {
            "auth": "/api/auth/login, /api/auth/register, /api/auth/me",
            "outfit": "/api/outfit/analyze",
            "charts": "/api/charts/analyze",
            "traffic": "/api/traffic/analyze",
            "food": "/api/food/analyze",
            "colorshade": "/api/colorshade/analyze, /api/colorshade/simulate"
        }
    }

@app.get("/api/health")
async def health():
    """Detailed health check"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "outfit_buddy": "available",
            "charts_buddy": "available",
            "traffic_buddy": "available",
            "food_buddy": "available",
            "colorshade_buddy": "available"
        }
    }

@app.get("/audio/{filename}")
async def get_audio(filename: str):
    """Serve audio files for traffic guidance"""
    audio_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'audio')
    file_path = os.path.join(audio_dir, filename)
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Audio file not found")
    
    return FileResponse(file_path, media_type="audio/mpeg")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

