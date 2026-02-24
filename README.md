# Karaoke Application

A complete end-to-end karaoke system with a web portal for song management, source separation, and an Android app for singing with voice analysis.

## Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│              Web Portal (React/HTML)                │
│  - Upload songs                                     │
│  - Manage metadata                                  │
│  - Automatic source separation on upload           │
└────────────────┬────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────┐
│         Backend API (Flask + Python)                │
│  - Song management                                  │
│  - Demucs source separation                         │
│  - Voice analysis & classification                  │
│  - Pitch detection                                  │
└────────────────┬────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────┐
│          Android App (Kotlin)                       │
│  - Search/browse songs                              │
│  - Singing with volume control                      │
│  - Real-time voice recording                        │
│  - Voice analysis results                           │
└─────────────────────────────────────────────────────┘
```

## Components

### 1. Backend (Python Flask)

**Location:** `/backend/`

**Features:**
- RESTful API for all operations
- Song upload and metadata storage
- Audio source separation using Demucs model
- Voice pitch detection using librosa
- Voice type classification (Soprano, Alto, Tenor, Bass)

**Dependencies:**
- Flask: Web framework
- librosa: Audio processing & pitch detection
- Demucs: Source separation model
- Torch: Deep learning backend

**Setup:**
```bash
cd backend
pip install -r requirements.txt
python run.py
```

**Key Endpoints:**
- `POST /api/auth/signup` - Create account (username + PIN)
- `POST /api/auth/login` - Log in and receive bearer token
- `GET /api/songs` - List all songs
- `POST /api/songs` - Upload song and automatically separate sources
- `GET /api/songs/<id>/instrumental` - Get instrumental audio
- `GET /api/songs/<id>/vocal` - Get vocal reference
- `POST /api/voice/analyze` - Analyze voice recording
- `POST /api/history` - Save singing result history
- `GET /api/history` - List current user's singing history

### 2. Web Portal

**Location:** `/web-portal/index.html`

**Features:**
- Username + PIN signup/login
- Song upload interface
- Metadata input (title, artist)
- Song management and deletion (user-scoped)
- Source separation status tracking
- Singing history view (time, song, analysis result)
- Clean, responsive UI

**Usage:**
```bash
# Open in browser
open /web-portal/index.html
# Or run a local server:
cd web-portal
python -m http.server 8000
# Visit http://localhost:8000
```

### 3. Android App

**Location:** `/android-app/`

**Features:**
- Login before accessing songs
- Browse and search songs
- Real-time playback with volume mixing
- Pause/resume playback button
- Voice recording during singing
- Automatic voice analysis when song ends
- Voice type classification and note range display
- History submission after each completed analysis

**Architecture:**
- MainActivity: Browse available songs
- SingingActivity: Sing along to backing track
- AudioManager: Handle playback and recording
- ApiClient: Network communication

## How It Works

### Singing Flow

1. **Upload Phase (Web Portal)**
   - User uploads MP3/WAV file
   - Enters song metadata (title, artist)
   - System extracts audio duration

2. **Separation Phase (Backend)**
   - Demucs model analyzes original audio
   - Separates into vocals, drums, bass, other
   - Sums non-vocal sources for instrumental track
   - Stores both stems

3. **Singing Phase (Android)**
   - User selects a song
   - Adjusts vocal/instrumental balance with slider
   - Records their voice while backing track plays
   - System captures raw vocal recording

4. **Analysis Phase (Backend)**
   - Detects fundamental frequency using librosa's pyin algorithm
   - Extracts valid pitch frames (voiced segments)
   - Calculates statistics: min, max, median pitch
   - Classifies voice type based on frequency ranges

## Voice Classification Logic

The voice classification uses frequency-based analysis:

**Voice Type Ranges (typical):**
- **Soprano**: 262 Hz (C4) - 1047 Hz (C6), median ~440-700 Hz
- **Alto**: 196 Hz (G3) - 698 Hz (F5), median ~349-523 Hz
- **Tenor**: 147 Hz (D3) - 494 Hz (B4), median ~262-349 Hz
- **Bass**: 82 Hz (E2) - 349 Hz (F4), median ~110-196 Hz

**Scoring System:**
- Median pitch overlap with typical range: 70% weight
- Actual pitch range fit: 30% weight

**Example Result:**
```
Voice Type: SOPRANO
Confidence: 92.3%

Range:
Lowest: C4 (262 Hz)
Highest: C6 (1047 Hz)
Range Span: 785 Hz
```

## Quick Start

### Prerequisites
- Python 3.8+
- pip
- (Optional) Android SDK for building app

### Docker Quick Start

```bash
# From repo root
docker compose up --build

# Web portal
# http://localhost:8000
#
# Backend API
# http://localhost:5001/api/health
```

### 1. Start Backend

```bash
cd backend
pip install -r requirements.txt
python run.py
# Server runs on http://localhost:5001
```

### 2. Open Web Portal

```bash
# Option A: Direct file
open web-portal/index.html

# Option B: Local server
cd web-portal
python -m http.server 8000
# Open http://localhost:8000
```

### 3. Upload a Song

1. In web portal, click "Upload Song"
2. Enter title and artist
3. Select an MP3/WAV file
4. Click "Upload Song"

### 4. Separation Runs Automatically

1. Upload starts source separation immediately
2. Wait for processing (takes ~30 seconds for 3-minute song)
3. Song status changes to "✓ Separated" when done

### 5. Build & Run Android App

```bash
cd android-app

# Build with Gradle
gradle assembleDebug

# Or with Android Studio
# - Open the project
# - Build > Build Bundle(s) / APK(s)
# - Run on emulator or device
```

### 6. Test on Android

1. Launch the app
2. Sign up or log in with username + PIN
3. You'll see your own uploaded songs
4. Select a song → SingingActivity opens
5. Adjust balance slider (left = more instrumental, right = more vocals)
6. Click "Start Singing 🎤"
7. Use Pause/Resume to control playback when needed
8. When song ends, analysis is shown automatically
9. See your voice type and note range

## File Structure

```
karaoke/
├── backend/
│   ├── app/
│   │   ├── __init__.py        (Flask app factory)
│   │   ├── models.py          (Song data model)
│   │   ├── routes.py          (API endpoints)
│   │   ├── separation.py      (Demucs integration)
│   │   └── voice_analysis.py  (Pitch detection & classification)
│   ├── uploads/               (Original audio files)
│   ├── separated/             (Stems: vocal/instrumental)
│   ├── run.py                 (Entry point)
│   └── requirements.txt        (Python dependencies)
│
├── web-portal/
│   └── index.html             (Single-page app)
│
└── android-app/
    ├── build.gradle                      (Gradle module config)
    ├── settings.gradle                   (Gradle settings)
    ├── gradle.properties                 (Gradle properties)
    ├── src/
    │   ├── main/kotlin/com/karaoke/
    │   │   ├── MainActivity.kt           (Song browser)
    │   │   ├── SingingActivity.kt        (Main singing UI)
    │   │   ├── network/ApiClient.kt      (API calls)
    │   │   ├── audio/AudioManager.kt     (Playback & recording)
    │   │   └── ui/SongAdapter.kt         (RecyclerView adapter)
    │   └── main/res/
    │       ├── layout/                   (UI layouts)
    │       └── values/                   (String resources)
    └── proguard-rules.pro                (Release config)
```

## Key Technologies

### Backend
- **Flask**: Lightweight web framework
- **Librosa**: Audio analysis (pitch detection via pyin algorithm)
- **Demucs**: Facebook Research's source separation model
- **SoundFile**: Audio I/O

### Web Portal
- **Vanilla JavaScript**: No build step needed
- **HTML5 File API**: Audio file uploads
- **Fetch API**: REST communication

### Android
- **Kotlin**: Modern, safe language
- **OkHttp**: HTTP client
- **MediaPlayer**: Audio playback
- **AudioRecord**: Voice recording

## Design Decisions

### Source Separation
- **Chosen**: Demucs (Facebook Research)
- **Why**: State-of-the-art, open-source, handles various audio types
- **Fallback**: Simple frequency-based separation if Demucs unavailable

### Pitch Detection
- **Chosen**: librosa's pyin algorithm
- **Why**: Robust against noise, produces continuous F0 contours
- **Range**: C2 (65 Hz) to C7 (2093 Hz) to cover all voice types

### Voice Classification
- **Approach**: Frequency-based statistical analysis
- **Reasoning**: Doesn't require deep learning; fast, interpretable results
- **Handles**: Works with single-take recordings; doesn't need sustained notes

### Android Architecture
- **Separation**: API client, audio manager, UI adapters
- **Threading**: Background threads for network/audio to prevent ANR
- **Permissions**: Runtime permissions for recording

## Future Enhancements

1. **Better Voice Classification**
   - Train ML model on labeled vocal data
   - Add vibrato detection
   - Analyze formant frequencies for more accuracy

2. **Scoring & Feedback**
   - Compare user pitch with original vocal stem
   - Calculate accuracy percentage
   - Provide real-time pitch guidance

3. **Advanced Features**
   - Karaoke mode with lyrics display
   - Multiple takes with comparison
   - Social sharing of performances
   - Voice exercise suggestions based on classification

4. **Backend Optimization**
   - Cache separation results
   - Queue system for async separation jobs
   - Stream large audio files instead of loading entirely

## Troubleshooting

**Backend won't start:**
```bash
# Ensure all dependencies installed
pip install -r requirements.txt

# If Demucs fails to download model:
python -c "from demucs.pretrained import get_model; get_model('htdemucs')"
```

**Android won't connect to backend:**
- Ensure backend is running on `localhost:5001`
- Android emulator uses `10.0.2.2` to access host localhost
- Real device: use your machine's IP address

**Audio playback issues:**
- Check permissions in AndroidManifest.xml
- Verify audio files exist in separated folder
- Test with a sample MP3 first

**Voice analysis shows "unknown":**
- Ensure recording captured audio
- Record for at least 2-3 seconds
- Ensure quiet background (as per requirements)

## License

This project is provided as-is for demonstration purposes.

## Notes

This implementation prioritizes a working end-to-end demo over polished UI. The focus is on:
- ✅ Core functionality (upload → separate → analyze)
- ✅ Reasonable voice classification approach
- ✅ Clean architecture and modularity
- ⚠️ UI is functional but basic
- ⚠️ Error handling could be more comprehensive
- ⚠️ Android app tested structure (actual compilation requires Android SDK)
