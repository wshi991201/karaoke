"""
Voice analysis: pitch detection and voice type classification
"""
import librosa
import numpy as np
from scipy import signal
import warnings
warnings.filterwarnings('ignore')

def detect_pitch(waveform, sr, frame_length=2048, hop_length=512):
    """
    Detect fundamental frequency using autocorrelation
    
    Args:
        waveform: Audio waveform
        sr: Sample rate
        
    Returns:
        List of (time, frequency) tuples for detected pitches
    """
    # Use librosa's pyin for more robust pitch detection
    f0, voiced_flag, voiced_probs = librosa.pyin(
        waveform,
        fmin=librosa.note_to_hz('C2'),  # Lowest note is C2
        fmax=librosa.note_to_hz('C7'),  # Highest note is C7
        frame_length=frame_length
    )
    
    # Extract valid pitches (where voice is detected)
    valid_pitches = f0[voiced_flag]
    
    return {
        'all_pitches': f0,
        'valid_pitches': valid_pitches,
        'voiced_frames': voiced_flag,
        'frame_times': librosa.frames_to_time(
            np.arange(len(f0)),
            sr=sr,
            hop_length=512
        )
    }

def hz_to_note(hz):
    """Convert frequency in Hz to MIDI note number"""
    if hz <= 0:
        return None
    return 12 * np.log2(hz / 440.0) + 69

def note_to_name(midi_note):
    """Convert MIDI note number to note name"""
    if midi_note is None:
        return None
    
    note_names = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
    octave = int(midi_note) // 12 - 1
    note = int(midi_note) % 12
    return f"{note_names[note]}{octave}"

def classify_voice_type(pitch_analysis):
    """
    Classify voice type based on pitch range
    
    Voice types and their typical ranges (in Hz):
    - Soprano: 262 Hz (C4) - 1047 Hz (C6), avg ~440-700 Hz
    - Alto: 196 Hz (G3) - 698 Hz (F5), avg ~349-523 Hz
    - Tenor: 147 Hz (D3) - 494 Hz (B4), avg ~262-349 Hz
    - Bass: 82 Hz (E2) - 349 Hz (F4), avg ~110-196 Hz
    
    Args:
        pitch_analysis: Result from detect_pitch()
        
    Returns:
        dict with voice_type, confidence, and detailed analysis
    """
    valid_pitches = pitch_analysis['valid_pitches']
    
    if len(valid_pitches) == 0:
        return {
            'voice_type': 'unknown',
            'confidence': 0,
            'reason': 'No valid pitch detected',
            'analysis': {
                'lowest_note': None,
                'lowest_frequency': 0.0,
                'highest_note': None,
                'highest_frequency': 0.0,
                'median_note': None,
                'median_frequency': 0.0,
                'mean_frequency': 0.0,
                'pitch_range': 0.0,
                'num_voiced_frames': 0
            },
            'scores': {}
        }
    
    # Calculate statistics
    min_pitch = np.min(valid_pitches)
    max_pitch = np.max(valid_pitches)
    median_pitch = np.median(valid_pitches)
    mean_pitch = np.mean(valid_pitches)
    
    # Define voice type ranges (in Hz)
    voice_ranges = {
        'soprano': {'min': 262, 'max': 1047, 'typical_low': 349, 'typical_high': 784},
        'alto': {'min': 196, 'max': 698, 'typical_low': 262, 'typical_high': 523},
        'tenor': {'min': 147, 'max': 494, 'typical_low': 196, 'typical_high': 349},
        'bass': {'min': 82, 'max': 349, 'typical_low': 110, 'typical_high': 196}
    }
    
    # Score each voice type based on overlap with typical range
    scores = {}
    for voice_type, range_info in voice_ranges.items():
        # Check if the median pitch falls within the typical range
        typical_low = range_info['typical_low']
        typical_high = range_info['typical_high']
        
        # Calculate overlap score
        if median_pitch < typical_low:
            score = max(0, 1 - (typical_low - median_pitch) / (typical_low / 2))
        elif median_pitch > typical_high:
            score = max(0, 1 - (median_pitch - typical_high) / (typical_high / 2))
        else:
            score = 1.0  # Perfect overlap
        
        # Bonus for range fit
        range_span = max_pitch - min_pitch
        range_fit = min(1.0, range_span / (range_info['max'] - range_info['min']))
        
        scores[voice_type] = score * 0.7 + range_fit * 0.3
    
    # Get best match
    best_type = max(scores, key=scores.get)
    confidence = scores[best_type]
    
    # Find notes
    min_note = note_to_name(hz_to_note(min_pitch))
    max_note = note_to_name(hz_to_note(max_pitch))
    median_note = note_to_name(hz_to_note(median_pitch))
    
    return {
        'voice_type': best_type,
        'confidence': float(confidence),
        'analysis': {
            'lowest_note': min_note,
            'lowest_frequency': float(min_pitch),
            'highest_note': max_note,
            'highest_frequency': float(max_pitch),
            'median_note': median_note,
            'median_frequency': float(median_pitch),
            'mean_frequency': float(mean_pitch),
            'pitch_range': float(max_pitch - min_pitch),
            'num_voiced_frames': int(np.sum(pitch_analysis['voiced_frames']))
        },
        'scores': {k: float(v) for k, v in scores.items()}
    }

def analyze_vocal_file(filepath):
    """
    Complete analysis of a vocal recording
    
    Args:
        filepath: Path to audio file
        
    Returns:
        Analysis results including pitch and voice classification
    """
    try:
        # Load audio
        waveform, sr = librosa.load(filepath, sr=None, mono=True)
        
        # Detect pitch
        pitch_analysis = detect_pitch(waveform, sr)
        
        # Classify voice
        voice_classification = classify_voice_type(pitch_analysis)
        analysis_block = voice_classification.get('analysis', {})
        
        return {
            'status': 'success',
            'voice_type': voice_classification['voice_type'],
            'confidence': voice_classification['confidence'],
            'highest_note': analysis_block.get('highest_note'),
            'highest_frequency': analysis_block.get('highest_frequency', 0.0),
            'lowest_note': analysis_block.get('lowest_note'),
            'lowest_frequency': analysis_block.get('lowest_frequency', 0.0),
            'median_note': analysis_block.get('median_note'),
            'pitch_range': analysis_block.get('pitch_range', 0.0),
            'reason': voice_classification.get('reason'),
            'detailed_analysis': voice_classification
        }
    
    except Exception as e:
        return {
            'status': 'error',
            'error': str(e)
        }
