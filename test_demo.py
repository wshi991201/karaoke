#!/usr/bin/env python
"""
Quick test script to verify the karaoke system works
"""
import os
import sys
import json
import time
import requests
import numpy as np
from pathlib import Path

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from app import create_app
from app.models import Database, Song
from app.voice_analysis import analyze_vocal_file
import librosa
import soundfile as sf

API_URL = "http://localhost:5000/api"

def test_voice_analysis_offline():
    """Test voice analysis without server"""
    print("\n" + "="*60)
    print("Testing Voice Analysis (Offline)")
    print("="*60)
    
    # Create a synthetic test voice recording
    duration = 3  # seconds
    sr = 44100
    t = np.linspace(0, duration, int(sr * duration))
    
    # Simulate a soprano voice: fundamental frequency 440 Hz (A4) with harmonics
    fundamental = 440  # Hz
    voice = (
        np.sin(2 * np.pi * fundamental * t) * 0.3 +  # Fundamental
        np.sin(2 * np.pi * fundamental * 2 * t) * 0.15 +  # 2nd harmonic
        np.sin(2 * np.pi * fundamental * 3 * t) * 0.1   # 3rd harmonic
    )
    
    # Add some variation (vibrato)
    vibrato_freq = 5  # Hz
    vibrato_depth = 20  # Hz
    voice *= (1 + 0.1 * np.sin(2 * np.pi * vibrato_freq * t))
    
    # Add slight noise
    voice += np.random.normal(0, 0.01, len(voice))
    
    # Normalize
    voice = voice / (np.max(np.abs(voice)) + 1e-6)
    
    # Save test file
    test_file = "/tmp/test_voice.wav"
    sf.write(test_file, voice, sr)
    
    # Analyze
    result = analyze_vocal_file(test_file)
    
    print(f"\nTest Voice File: {test_file}")
    print(f"Status: {result['status']}")
    print(f"\nResults:")
    print(f"  Voice Type: {result['voice_type'].upper() if result['voice_type'] else 'N/A'}")
    print(f"  Confidence: {result['confidence']*100:.1f}%" if result['confidence'] else "N/A")
    print(f"  Lowest Note: {result['lowest_note']} ({result['lowest_frequency']:.0f} Hz)")
    print(f"  Highest Note: {result['highest_note']} ({result['highest_frequency']:.0f} Hz)")
    print(f"  Pitch Range: {result['pitch_range']:.0f} Hz")
    
    # Show detailed breakdown
    if 'detailed_analysis' in result:
        scores = result['detailed_analysis']['scores']
        print(f"\nVoice Type Scores:")
        for voice_type, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
            print(f"  {voice_type.capitalize()}: {score*100:.1f}%")

def test_api_connection():
    """Test backend API connection"""
    print("\n" + "="*60)
    print("Testing Backend API Connection")
    print("="*60)
    
    try:
        response = requests.get(f"{API_URL}/health", timeout=2)
        if response.status_code == 200:
            print("✓ Backend API is running!")
            return True
    except requests.exceptions.ConnectionError:
        print("✗ Cannot connect to backend at http://localhost:5000")
        print("  Make sure to run: cd backend && python run.py")
        return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

def test_song_upload(demo_file_path):
    """Test song upload"""
    print("\n" + "="*60)
    print("Testing Song Upload")
    print("="*60)
    
    if not os.path.exists(demo_file_path):
        print(f"✗ Demo file not found: {demo_file_path}")
        return None
    
    try:
        with open(demo_file_path, 'rb') as f:
            files = {'file': f}
            data = {
                'title': 'Test Song',
                'artist': 'Test Artist'
            }
            response = requests.post(f"{API_URL}/songs", files=files, data=data, timeout=10)
        
        if response.status_code == 201:
            result = response.json()
            song_id = result['song']['id']
            print(f"✓ Song uploaded successfully!")
            print(f"  Song ID: {song_id}")
            return song_id
        else:
            print(f"✗ Upload failed: {response.json()}")
            return None
    except Exception as e:
        print(f"✗ Error: {e}")
        return None

def test_source_separation(song_id):
    """Test source separation"""
    print("\n" + "="*60)
    print("Testing Source Separation")
    print("="*60)
    
    try:
        print(f"Separating audio for song {song_id}...")
        response = requests.post(f"{API_URL}/songs/{song_id}/separate", timeout=120)
        
        if response.status_code == 200:
            result = response.json()
            song = result['song']
            print(f"✓ Separation completed!")
            print(f"  Vocal file: {song['vocal_file']}")
            print(f"  Instrumental file: {song['instrumental_file']}")
            return True
        else:
            print(f"✗ Separation failed: {response.json()}")
            return False
    except Exception as e:
        print(f"✗ Error: {e}")
        return False

def create_demo_audio():
    """Create a demo audio file for testing"""
    print("\nCreating demo audio file...")
    
    duration = 10  # seconds
    sr = 44100
    t = np.linspace(0, duration, int(sr * duration))
    
    # Create a simple melody with speech-like qualities
    # Mixture of frequencies in voice range
    frequencies = 150 + 50 * np.sin(2 * np.pi * 0.5 * t)  # Varying pitch
    waveform = np.sin(2 * np.pi * frequencies * t / sr)
    
    # Add harmonics
    waveform += 0.3 * np.sin(4 * np.pi * frequencies * t / sr)
    
    # Add some background "instrumental"
    waveform += 0.2 * np.sin(2 * np.pi * 100 * t)  # Bass
    waveform += 0.15 * np.sin(2 * np.pi * 200 * t)  # Kick
    
    # Normalize
    waveform = waveform / (np.max(np.abs(waveform)) + 1e-6)
    
    demo_file = "/tmp/demo_song.wav"
    sf.write(demo_file, waveform, sr)
    
    print(f"✓ Demo file created: {demo_file}")
    return demo_file

def list_songs():
    """List all songs on the server"""
    print("\n" + "="*60)
    print("Available Songs on Server")
    print("="*60)
    
    try:
        response = requests.get(f"{API_URL}/songs", timeout=5)
        songs = response.json()
        
        if not songs:
            print("No songs uploaded")
            return
        
        print(f"\nTotal songs: {len(songs)}\n")
        for song in songs:
            status = "✓ Separated" if song['separated'] else "⏳ Pending"
            print(f"• {song['title']} - {song['artist']}")
            print(f"  ID: {song['id']}")
            print(f"  Duration: {song['duration']:.1f}s")
            print(f"  Status: {status}\n")
    except Exception as e:
        print(f"Error: {e}")

def main():
    print("""
    ╔══════════════════════════════════════════════════════╗
    ║        Karaoke System - Integration Test             ║
    ╚══════════════════════════════════════════════════════╝
    """)
    
    # Test 1: Voice analysis (offline, no backend needed)
    test_voice_analysis_offline()
    
    # Test 2: Check backend connection
    api_available = test_api_connection()
    
    if not api_available:
        print("\n" + "="*60)
        print("Backend Tests Skipped")
        print("="*60)
        print("\nTo complete testing, start the backend:")
        print("  cd backend")
        print("  python run.py")
        print("\nThen run this script again.")
        return
    
    # Test 3: Create demo audio
    demo_file = create_demo_audio()
    
    # Test 4: Upload song
    song_id = test_song_upload(demo_file)
    if not song_id:
        print("\nCouldn't proceed with separation test.")
        return
    
    # Test 5: Separate audio (may take a minute)
    test_source_separation(song_id)
    
    # Test 6: List songs
    list_songs()
    
    print("\n" + "="*60)
    print("Testing Complete!")
    print("="*60)
    print("""
    Next Steps:
    1. Open web portal: open web-portal/index.html
    2. Upload a real song using the web UI
    3. Run source separation
    4. Build and run Android app to test singing
    
    For more details, see README.md
    """)

if __name__ == '__main__':
    main()
