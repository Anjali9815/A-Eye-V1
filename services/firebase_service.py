"""
Firebase Service - Handles user authentication and data storage.
Falls back to in-memory storage if Firebase is not configured.
"""
import os
from typing import Optional, Dict, Any
from dotenv import load_dotenv

load_dotenv()

class FirebaseService:
    """Service for Firebase integration (optional)"""
    
    def __init__(self):
        self.firebase_available = False
        self.db = None
        self.auth = None
        self.firestore = None  # Store firestore module reference
        
        # Check if Firebase is configured
        firebase_project_id = os.getenv("FIREBASE_PROJECT_ID")
        firebase_private_key = os.getenv("FIREBASE_PRIVATE_KEY")
        firebase_client_email = os.getenv("FIREBASE_CLIENT_EMAIL")
        
        if firebase_project_id and firebase_private_key and firebase_client_email:
            try:
                import firebase_admin
                from firebase_admin import credentials, firestore, auth
                self.firestore = firestore  # Store reference
                
                # Initialize Firebase Admin SDK
                if not firebase_admin._apps:
                    # Handle private key - it might be in .env with \n or actual newlines
                    # Remove quotes if present, then handle newlines
                    private_key = firebase_private_key.strip()
                    if private_key.startswith('"') and private_key.endswith('"'):
                        private_key = private_key[1:-1]  # Remove surrounding quotes
                    if private_key.startswith("'") and private_key.endswith("'"):
                        private_key = private_key[1:-1]  # Remove surrounding quotes
                    
                    # Replace escaped newlines with actual newlines
                    private_key = private_key.replace('\\n', '\n')
                    # Also handle if it's already got newlines but they're escaped differently
                    private_key = private_key.replace('\\r\\n', '\n')
                    private_key = private_key.replace('\\r', '\n')
                    
                    # Ensure the key has proper BEGIN/END markers
                    if not private_key.startswith('-----BEGIN'):
                        raise ValueError("Private key must start with '-----BEGIN PRIVATE KEY-----'")
                    if not private_key.endswith('-----END PRIVATE KEY-----\n') and not private_key.endswith('-----END PRIVATE KEY-----'):
                        # Add newline at end if missing
                        if not private_key.endswith('\n'):
                            private_key += '\n'
                    
                    cred = credentials.Certificate({
                        "type": "service_account",
                        "project_id": firebase_project_id,
                        "private_key_id": os.getenv("FIREBASE_PRIVATE_KEY_ID", ""),
                        "private_key": private_key,
                        "client_email": firebase_client_email,
                        "client_id": os.getenv("FIREBASE_CLIENT_ID", ""),
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                        "token_uri": "https://oauth2.googleapis.com/token",
                        "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                        "client_x509_cert_url": os.getenv("FIREBASE_CLIENT_X509_CERT_URL", "")
                    })
                    
                    firebase_admin.initialize_app(cred)
                
                self.db = self.firestore.client()
                self.auth = auth
                self.firebase_available = True
                print("✓ Firebase initialized successfully")
            except ImportError:
                print("⚠ Firebase Admin SDK not installed. Install with: pip install firebase-admin")
            except Exception as e:
                error_msg = str(e)
                if "SERVICE_DISABLED" in error_msg or "firestore.googleapis.com" in error_msg:
                    print("⚠ Firestore API not enabled. Enable it at:")
                    print("   https://console.developers.google.com/apis/api/firestore.googleapis.com/overview")
                    print("   Falling back to in-memory storage")
                else:
                    print(f"⚠ Firebase initialization failed: {e}")
                    print("   Falling back to in-memory storage")
                self.firebase_available = False
        else:
            print("ℹ Firebase not configured. Using in-memory storage")
    
    def create_user(self, username: str, email: str, hashed_password: str, cvd_type: str, role: str = "user") -> bool:
        """Create a new user in Firebase"""
        if not self.firebase_available:
            return False
        
        try:
            user_ref = self.db.collection('users').document(username)
            user_ref.set({
                'username': username,
                'email': email,
                'hashed_password': hashed_password,
                'cvd_type': cvd_type,
                'role': role,
                'created_at': self.firestore.SERVER_TIMESTAMP if self.firestore and hasattr(self.firestore, 'SERVER_TIMESTAMP') else None,
                'updated_at': self.firestore.SERVER_TIMESTAMP if self.firestore and hasattr(self.firestore, 'SERVER_TIMESTAMP') else None
            })
            return True
        except Exception as e:
            print(f"Error creating user in Firebase: {e}")
            return False
    
    def get_user(self, username: str) -> Optional[Dict[str, Any]]:
        """Get user from Firebase"""
        if not self.firebase_available:
            return None
        
        try:
            user_ref = self.db.collection('users').document(username)
            user_doc = user_ref.get()
            
            if user_doc.exists:
                user_data = user_doc.to_dict()
                # Convert Firestore timestamps if needed
                return user_data
            return None
        except Exception as e:
            print(f"Error getting user from Firebase: {e}")
            return None
    
    def update_user(self, username: str, updates: Dict[str, Any]) -> bool:
        """Update user in Firebase"""
        if not self.firebase_available:
            return False
        
        try:
            user_ref = self.db.collection('users').document(username)
            if self.firestore and hasattr(self.firestore, 'SERVER_TIMESTAMP'):
                updates['updated_at'] = self.firestore.SERVER_TIMESTAMP
            user_ref.update(updates)
            return True
        except Exception as e:
            print(f"Error updating user in Firebase: {e}")
            return False
    
    def delete_user(self, username: str) -> bool:
        """Delete user from Firebase"""
        if not self.firebase_available:
            return False
        
        try:
            self.db.collection('users').document(username).delete()
            return True
        except Exception as e:
            print(f"Error deleting user from Firebase: {e}")
            return False
    
    def user_exists(self, username: str) -> bool:
        """Check if user exists in Firebase"""
        if not self.firebase_available:
            return False
        
        try:
            user_ref = self.db.collection('users').document(username)
            return user_ref.get().exists
        except Exception as e:
            print(f"Error checking user existence in Firebase: {e}")
            return False
    
    def save_analysis_result(self, username: str, service_type: str, result_data: Dict[str, Any]) -> bool:
        """Save analysis result to Firebase"""
        if not self.firebase_available:
            print(f"Firebase not available, skipping save for {service_type}")
            return False
        
        try:
            # All services: nested under username (username/documents/doc_id)
            collection_name = f"{service_type}_analysis"
            
            # Format: service_analysis/{username}/documents/{doc_id}
            analysis_ref = self.db.collection(collection_name).document(username).collection('documents').document()
            
            data = {
                'username': username,
                'service_type': service_type,
                'result': result_data,
                'created_at': self.firestore.SERVER_TIMESTAMP if self.firestore and hasattr(self.firestore, 'SERVER_TIMESTAMP') else None
            }
            
            analysis_ref.set(data)
            print(f"✓ Saved {service_type} analysis to Firebase for user {username}")
            return True
        except Exception as e:
            print(f"❌ Error saving {service_type} analysis to Firebase: {e}")
            return False
    
    def get_user_analyses(self, username: str, service_type: Optional[str] = None, limit: int = 50) -> list:
        """Get user's analysis history from Firebase"""
        if not self.firebase_available:
            return []
        
        try:
            if service_type:
                collection_name = f"{service_type}_analysis"
                query = self.db.collection(collection_name).where('username', '==', username)
            else:
                # If no service type, we'd need to query all collections
                # For simplicity, return empty for now
                return []
            
            query = query.order_by('created_at', direction=self.firestore.Query.DESCENDING).limit(limit)
            
            docs = query.stream()
            results = []
            for doc in docs:
                data = doc.to_dict()
                data['id'] = doc.id
                results.append(data)
            
            return results
        except Exception as e:
            print(f"Error getting user analyses from Firebase: {e}")
            return []

