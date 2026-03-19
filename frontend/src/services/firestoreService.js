import { initializeApp } from 'firebase/app';
import { getFirestore, collection, addDoc, serverTimestamp } from 'firebase/firestore';
import { getAuth } from 'firebase/auth';

// Firebase configuration from environment variables
const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET,
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
};

// Check if Firebase config is available
let db = null;
let auth = null;
let firebaseInitialized = false;

if (firebaseConfig.apiKey && firebaseConfig.projectId) {
  try {
    const app = initializeApp(firebaseConfig);
    db = getFirestore(app);
    auth = getAuth(app);
    firebaseInitialized = true;
    console.log('✓ Firestore initialized');
    console.log('  Project:', firebaseConfig.projectId);
  } catch (error) {
    console.error('❌ Firestore initialization error:', error);
  }
} else {
  console.warn('⚠ Firebase config incomplete. Missing:', {
    apiKey: !firebaseConfig.apiKey,
    projectId: !firebaseConfig.projectId,
  });
}

// Helper function to flatten and compress analysis data
const compressAnalysis = (analysisData) => {
  if (!analysisData) return {};
  
  const compressed = {};
  const MAX_STRING_LENGTH = 2000;
  const MAX_FIELD_LENGTH = 1000;
  
  // Fields that can have longer text (descriptions, assessments)
  const longTextFields = [
    'outfit_description', 
    'rule_based_assessment', 
    'ai_analysis',
    'assessment',
    'ai_description'
  ];
  
  // Process each field in the analysis data
  Object.keys(analysisData).forEach(key => {
    const value = analysisData[key];
    
    if (value === null || value === undefined) {
      // Skip null/undefined values
      return;
    }
    
    if (typeof value === 'string') {
      // Compress long strings
      if (longTextFields.includes(key)) {
        compressed[key] = value.substring(0, MAX_STRING_LENGTH);
      } else {
        compressed[key] = value.substring(0, MAX_FIELD_LENGTH);
      }
    } else if (typeof value === 'object') {
      // For objects/arrays, only include if reasonably sized
      const jsonStr = JSON.stringify(value);
      if (jsonStr.length < 5000) {
        compressed[key] = value;
      } else {
        // For oversized objects, try to extract key info
        if (Array.isArray(value)) {
          // For arrays, keep first few items
          compressed[key] = value.slice(0, 5);
        }
        // Otherwise skip very large objects
      }
    } else {
      // Include primitives (numbers, booleans, etc.)
      compressed[key] = value;
    }
  });
  
  return compressed;
};

export const saveAnalysisToFirestore = async (username, serviceName, analysisData, fileUrl = null) => {
  if (!firebaseInitialized || !db) {
    console.warn('⚠ Firestore not initialized');
    return null;
  }

  try {
    // Create collection path: {serviceName}_analysis/{userId}/documents
    // Example: outfit_analysis/anjali/documents
    const userCollection = collection(db, `${serviceName}_analysis`, username, 'documents');
    
    console.log('🔍 Raw analysis data:', analysisData);
    console.log('🔍 Analysis data type:', typeof analysisData);
    console.log('🔍 Analysis data keys:', Object.keys(analysisData || {}));
    
    // Compress the analysis data to stay under Firestore limits
    const compressedAnalysis = compressAnalysis(analysisData);
    
    console.log('✂️ Compressed analysis:', compressedAnalysis);
    console.log('✂️ Compressed keys:', Object.keys(compressedAnalysis || {}));
    
    const docData = {
      service: serviceName,
      analysis: compressedAnalysis,
      timestamp: serverTimestamp(),
    };

    // Add fileUrl if available (stored in Firebase Storage)
    if (fileUrl) {
      docData.fileUrl = fileUrl;
    }

    console.log('📝 Saving to Firestore:', { path: `${serviceName}_analysis/${username}/documents`, docData });
    const docRef = await addDoc(userCollection, docData);
    console.log(`✓ Analysis saved to Firestore at ${serviceName}_analysis/${username}/documents/${docRef.id}`);
    console.log('📊 Document ID:', docRef.id);
    return docRef.id;
  } catch (error) {
    console.error('❌ Firestore save error:', error);
    console.error('Error code:', error.code);
    console.error('Error message:', error.message);
    console.error('Full error:', error);
    return null;
  }
};

export const isFirestoreEnabled = () => firebaseInitialized;
