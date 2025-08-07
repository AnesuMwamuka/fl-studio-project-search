import numpy as np
import json
import logging
from typing import Optional, List, Tuple
import os

logger = logging.getLogger(__name__)

try:
    import librosa
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False
    logger.warning("librosa not available - audio fingerprinting disabled")

class AudioFingerprinter:
    """Generate audio fingerprints for sample matching"""
    
    def __init__(self, sample_rate: int = 22050, n_mfcc: int = 13):
        self.sample_rate = sample_rate
        self.n_mfcc = n_mfcc
        self.hop_length = 512
        self.n_fft = 2048
    
    def generate_fingerprint(self, audio_path: str) -> Optional[str]:
        """Generate audio fingerprint from file"""
        if not LIBROSA_AVAILABLE:
            logger.warning("Cannot generate fingerprint - librosa not available")
            return None
        
        if not os.path.exists(audio_path):
            logger.error(f"Audio file not found: {audio_path}")
            return None
        
        try:
            # Load audio file
            y, sr = librosa.load(audio_path, sr=self.sample_rate, duration=30.0)  # Limit to 30 seconds
            
            if len(y) == 0:
                logger.warning(f"Empty audio file: {audio_path}")
                return None
            
            # Extract features
            features = self._extract_features(y, sr)
            
            # Serialize to JSON
            fingerprint = {
                'mfcc_mean': features['mfcc_mean'].tolist(),
                'mfcc_std': features['mfcc_std'].tolist(),
                'spectral_centroid': features['spectral_centroid'],
                'spectral_rolloff': features['spectral_rolloff'],
                'zero_crossing_rate': features['zero_crossing_rate'],
                'tempo': features['tempo'],
                'duration': len(y) / sr
            }
            
            return json.dumps(fingerprint)
        
        except Exception as e:
            logger.error(f"Error generating fingerprint for {audio_path}: {e}")
            return None
    
    def _extract_features(self, y: np.ndarray, sr: int) -> dict:
        """Extract audio features for fingerprinting"""
        features = {}
        
        # MFCC features
        mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=self.n_mfcc, 
                                   hop_length=self.hop_length, n_fft=self.n_fft)
        features['mfcc_mean'] = np.mean(mfcc, axis=1)
        features['mfcc_std'] = np.std(mfcc, axis=1)
        
        # Spectral features
        spectral_centroids = librosa.feature.spectral_centroid(y=y, sr=sr, 
                                                              hop_length=self.hop_length)[0]
        features['spectral_centroid'] = float(np.mean(spectral_centroids))
        
        spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr, 
                                                           hop_length=self.hop_length)[0]
        features['spectral_rolloff'] = float(np.mean(spectral_rolloff))
        
        # Zero crossing rate
        zcr = librosa.feature.zero_crossing_rate(y, hop_length=self.hop_length)[0]
        features['zero_crossing_rate'] = float(np.mean(zcr))
        
        # Tempo
        tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
        features['tempo'] = float(tempo)
        
        return features
    
    def compare_fingerprints(self, fp1_str: str, fp2_str: str) -> float:
        """Compare two fingerprints and return similarity score (0-1)"""
        try:
            fp1 = json.loads(fp1_str)
            fp2 = json.loads(fp2_str)
            
            similarities = []
            
            # Compare MFCC features
            mfcc1_mean = np.array(fp1['mfcc_mean'])
            mfcc2_mean = np.array(fp2['mfcc_mean'])
            mfcc_similarity = 1.0 - np.linalg.norm(mfcc1_mean - mfcc2_mean) / (
                np.linalg.norm(mfcc1_mean) + np.linalg.norm(mfcc2_mean) + 1e-10)
            similarities.append(mfcc_similarity * 0.4)  # Weight: 40%
            
            # Compare spectral centroid
            sc_diff = abs(fp1['spectral_centroid'] - fp2['spectral_centroid'])
            sc_similarity = 1.0 / (1.0 + sc_diff / 1000.0)  # Normalize
            similarities.append(sc_similarity * 0.2)  # Weight: 20%
            
            # Compare tempo
            tempo_diff = abs(fp1['tempo'] - fp2['tempo'])
            tempo_similarity = 1.0 / (1.0 + tempo_diff / 20.0)  # Normalize
            similarities.append(tempo_similarity * 0.2)  # Weight: 20%
            
            # Compare zero crossing rate
            zcr_diff = abs(fp1['zero_crossing_rate'] - fp2['zero_crossing_rate'])
            zcr_similarity = 1.0 / (1.0 + zcr_diff * 10.0)  # Normalize
            similarities.append(zcr_similarity * 0.2)  # Weight: 20%
            
            return max(0.0, min(1.0, sum(similarities)))
        
        except Exception as e:
            logger.error(f"Error comparing fingerprints: {e}")
            return 0.0
    
    def find_similar_samples(self, target_fingerprint: str, sample_fingerprints: List[Tuple[int, str]], 
                           threshold: float = 0.7) -> List[Tuple[int, float]]:
        """Find similar samples based on fingerprint comparison"""
        similar_samples = []
        
        for sample_id, fp_str in sample_fingerprints:
            if fp_str:
                similarity = self.compare_fingerprints(target_fingerprint, fp_str)
                if similarity >= threshold:
                    similar_samples.append((sample_id, similarity))
        
        # Sort by similarity (highest first)
        similar_samples.sort(key=lambda x: x[1], reverse=True)
        return similar_samples

# Global instance
fingerprinter = AudioFingerprinter()
