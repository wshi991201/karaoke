# Karaoke Application - Architecture & Design

## System Overview

The karaoke application is a distributed system with three main components:

```
┌──────────────┐         ┌──────────────┐         ┌──────────────┐
│  Web Portal  │◄───────►│   Backend    │◄───────►│  Android App │
│  (Browser)   │         │   (Flask)    │         │   (Mobile)   │
└──────────────┘         └──────────────┘         └──────────────┘
                               ▲
                               │
                    ┌──────────┴──────────┐
                    │                     │
              ┌─────▼──────┐        ┌─────▼──────┐
              │  Librosa   │        │  Demucs    │
              │   (Pitch   │        │  (Source   │
              │ Detection) │        │ Separation)│
              └────────────┘        └────────────┘
```

## Component Breakdown

### 1. Backend (Flask Application)

**Purpose:** Central service for all operations

**Responsibilities:**
- REST API for mobile and web clients
- File storage and management
- Audio processing coordination
- Voice analysis and classification

**Key Modules:**

#### `app/__init__.py` - App Factory
- Creates Flask application with configuration
- Sets up upload/separated folders
- Registers API blueprints

#### `app/models.py` - Data Model
- `Song`: Represents a karaoke song
  - Metadata: title, artist, duration
  - Files: original, vocal stem, instrumental stem
  - Status: separated or pending

- `Database`: Simple JSON-based persistence
  - `songs.json` stores all song metadata
  - In-memory operations for speed

#### `app/routes.py` - API Endpoints

**Song Management:**
- `GET /api/songs` - List all songs
- `GET /api/songs/<id>` - Get specific song
- `POST /api/songs` - Upload new song
- `DELETE /api/songs/<id>` - Delete song
- `POST /api/songs/<id>/separate` - Start separation

**Audio Streaming:**
- `GET /api/songs/<id>/instrumental` - Stream backing track
- `GET /api/songs/<id>/vocal` - Stream vocal reference

**Voice Analysis:**
- `POST /api/voice/analyze` - Analyze recorded voice

**Health:**
- `GET /api/health` - Health check

#### `app/separation.py` - Source Separation

**Primary Method: Demucs**
- State-of-the-art open-source model
- Trained on diverse music genres
- Returns 4 stems: vocals, drums, bass, other
- Handling: Combine non-vocal stems for instrumental

**Fallback Method: Frequency-Based**
- High-pass filter (>1000 Hz) for vocals
- Low-pass filter (<1500 Hz) for instrumental
- Used if Demucs unavailable

**Process:**
```
Input Audio (WAV/MP3)
        │
        ▼
   Load with librosa (44.1 kHz, mono)
        │
        ▼
   ┌─────────────┐
   │ Try Demucs? │
   └──┬──────┬───┘
      │      │
     Yes    No
      │      │
      ▼      ▼
   Demucs  Freq-Based
   (4 stems) (2 stems)
      │      │
      ▼      ▼
   Recombine stems
        │
        ▼
   Write WAV files
        │
        ▼
   Return filenames
```

#### `app/voice_analysis.py` - Pitch Detection & Classification

**Pitch Detection (Librosa pyin):**
- Probabilistic YIN algorithm with PYIN refinement
- Detects fundamental frequency (F0) per frame
- Handles voiced/unvoiced distinction
- Range: C2 (65 Hz) to C7 (2093 Hz)

**Voice Classification Algorithm:**

1. **Extract Metrics:**
   - Min, max, median pitch across all voiced frames
   - Pitch range (max - min)

2. **Score Each Voice Type:**
   ```
   for each voice_type in [soprano, alto, tenor, bass]:
       median_score = overlap_with_typical_range(median_pitch)
       range_score = fit_within_full_range(pitch_range)
       total_score = 0.7 * median_score + 0.3 * range_score
   ```

3. **Select Best Match:**
   - Voice type with highest score
   - Return confidence (0-1)

**Voice Type Ranges (Hz):**
```
Soprano: C4 (262) - C6 (1047)   [Typical: 440-700 Hz]
Alto:    G3 (196) - F5 (698)    [Typical: 349-523 Hz]
Tenor:   D3 (147) - B4 (494)    [Typical: 262-349 Hz]
Bass:    E2 (82)  - F4 (349)    [Typical: 110-196 Hz]
```

**Example Classification:**
```
Input: Recorded voice (3-5 seconds)
        │
        ▼
   Load & resample to 44.1 kHz
        │
        ▼
   Detect pitch using pyin
        │
        ▼
   Extract valid pitches (voiced frames only)
        │
        ▼
   Calculate statistics
        │
        ▼
   Score all 4 voice types
        │
        ▼
   Return: soprano (92.3% confidence)
           Lowest: C4 (262 Hz)
           Highest: C6 (1047 Hz)
```

### 2. Web Portal (HTML/JavaScript)

**Purpose:** User interface for song management

**Features:**

**Upload Tab:**
- Form for title, artist, audio file
- File type validation (MP3, WAV, FLAC, M4A, AAC)
- Progress indication

**Manage Tab:**
- List all uploaded songs
- Shows: title, artist, duration, separation status
- Actions:
  - "Separate Audio" button (triggers backend processing)
  - "Delete" button (removes song and files)
- Auto-refresh of song list

**Architecture:**
```html
┌─────────────────────────────────────┐
│         Header (Title)              │
├─────────────────────────────────────┤
│  Message Display (Success/Error)    │
├─────────────────────────────────────┤
│  Tabs: [Upload] [Manage Songs]      │
├─────────────────────────────────────┤
│  Upload Form                        │
│  - Title input                      │
│  - Artist input                     │
│  - File picker                      │
│  - Submit button                    │
├─────────────────────────────────────┤
│  OR                                 │
│  Songs List                         │
│  ┌──────────────────────────────┐  │
│  │ Song Card                    │  │
│  │ • Title - Artist             │  │
│  │ • Status badge               │  │
│  │ • [Separate] [Delete] buttons │  │
│  └──────────────────────────────┘  │
└─────────────────────────────────────┘
```

**JavaScript Logic:**
- Tab switching (upload ↔ manage)
- Form submission with FormData
- Fetch API for HTTP requests
- Event-driven UI updates
- Loading states and error handling

### 3. Android App (Kotlin)

**Purpose:** Mobile interface for singing experience

**Architecture:**

```
MainActivity (Browse)
    ↓
    └─ Loads songs list
       └─ Shows RecyclerView of available songs
          └─ Tap song → Start SingingActivity

SingingActivity (Sing)
    ├─ Loads song details
    ├─ Plays instrumental + vocal tracks
    ├─ SeekBar for volume balance control
    ├─ Buttons: Start Singing / Stop & Analyze
    ├─ Records user voice during singing
    └─ Analyzes voice & shows results

Supporting Classes:
├─ ApiClient: Network communication
│  ├─ Fetch song list
│  ├─ Download audio streams
│  └─ Send voice recording for analysis
├─ AudioManager: Playback & recording
│  ├─ Play instrumental/vocal tracks
│  ├─ Adjust volume
│  └─ Record microphone input
└─ SongAdapter: RecyclerView adapter
   └─ Displays song list
```

**Key Features:**

**Song Selection:**
- RecyclerView list with all available songs
- Title + artist display
- Tap to start singing

**Singing Interface:**
- Dual-track playback (instrumental + vocal reference)
- SeekBar for mixing:
  - Left (0): 100% instrumental, 0% vocal
  - Right (100): 0% instrumental, 100% vocal
  - Middle (50): 50/50 mix
- Start/Stop buttons
- Recording indicator

**Voice Analysis:**
- Sends recorded WAV to backend
- Displays results:
  - Voice type (Soprano/Alto/Tenor/Bass)
  - Confidence percentage
  - Highest/lowest note
  - Pitch range span

**Network Configuration:**
- Backend URL: `http://10.0.2.2:5000/api`
  - `10.0.2.2`: Android emulator host mapping
  - Real device: use machine's IP address

## Data Flow Examples

### Upload & Separation Flow

```
User (Web Portal)
    │
    ├─ Enter song metadata
    ├─ Select audio file
    └─ Click "Upload Song"
         │
         ▼
   Browser (FormData)
         │
         ▼
   Backend POST /api/songs
         │
         ▼
   Save file to uploads/
   Extract duration with librosa
   Create Song record
         │
         ▼
   Return song JSON with ID
         │
         ▼
   Web portal shows "Ready to separate"
    │
    ├─ User clicks "Separate Audio"
    └─ Backend POST /api/songs/<id>/separate
         │
         ▼
   Load original audio
         │
         ├─ Try Demucs (30 sec for 3-min song)
         │  └─ Process: stems → instrumental
         │
         └─ Or use fallback freq-based
              └─ High/low pass filters
         │
         ▼
   Write stem files to separated/
   Update Song.separated = true
         │
         ▼
   Return updated Song with file refs
         │
         ▼
   Web portal shows "✓ Separated"
```

### Singing Flow

```
User (Android)
    │
    ├─ Open app
    ├─ See song list
    ├─ Tap "Song Title"
    └─ SingingActivity opens
         │
         ▼
   Fetch song details: GET /api/songs/<id>
         │
         ▼
   Download and play:
   ├─ instrumental: GET /api/songs/<id>/instrumental
   └─ vocal ref: GET /api/songs/<id>/vocal
         │
         ▼
   User adjusts volume balance slider
   (MediaPlayer.setVolume for each track)
         │
         ├─ Click "Start Singing 🎤"
         │  └─ AudioRecord.startRecording()
         │     └─ Buffer microphone → WAV file
         │
         ├─ User sings along
         │
         └─ Click "Stop & Analyze"
              └─ AudioRecord.stopRecording()
                 └─ Flush file
                    │
                    ▼
                 POST /api/voice/analyze
                 (multipart form with WAV)
                    │
                    ▼
                 Backend:
                 ├─ Load voice WAV
                 ├─ Detect pitch (pyin)
                 ├─ Extract valid pitches
                 ├─ Classify voice type
                 └─ Return JSON
                    │
                    ▼
                 Android displays:
                 ├─ Voice Type: SOPRANO
                 ├─ Confidence: 92.3%
                 ├─ Lowest: C4 (262 Hz)
                 ├─ Highest: C6 (1047 Hz)
                 └─ Range Span: 785 Hz
```

## Design Decisions & Trade-offs

### Backend: Flask vs Django
**Chosen:** Flask
- **Pro:** Lightweight, minimal boilerplate
- **Con:** Manual setup for larger features
- **Why:** Simple API doesn't need Django's batteries

### Storage: JSON vs Database
**Chosen:** JSON file
- **Pro:** No DB setup, easy inspection
- **Con:** Single-file bottleneck, no real transactions
- **Why:** Demo/POC; easy to swap with SQLite/PostgreSQL later

### Separation: Demucs vs Spleeter
**Chosen:** Demucs (with Spleeter fallback option)
- **Pro:** Better quality, handles varied music
- **Con:** Slower, larger model
- **Why:** Production quality for singing experience

### Pitch Detection: Librosa's pyin
**Chosen:** Probabilistic YIN (pyin)
- **Pro:** Robust, handles real-world noise
- **Con:** Slower than simple autocorrelation
- **Why:** Must work with user singing (imperfect vocal)

### Voice Classification: Statistics vs ML
**Chosen:** Frequency-based statistics
- **Pro:** Interpretable, fast, no training data needed
- **Con:** Less accurate than trained ML model
- **Why:** Requirements emphasize interpretability; working system > perfect accuracy

### Audio Transport: Stream vs Download
**Chosen:** Stream (send_file)
- **Pro:** Better UX, no storage of duplicates
- **Con:** Network overhead on each play
- **Why:** Simple implementation; can cache client-side if needed

## Scalability Considerations

**Current Implementation (POC):**
- Single-threaded Flask (development server)
- File-based database
- No caching or queuing

**For Production Scale:**

1. **Backend:**
   - Use Gunicorn + multiple workers
   - Replace JSON with PostgreSQL
   - Add Redis for caching
   - Implement async job queue (Celery) for separations
   - Store files in S3/cloud storage

2. **Frontend:**
   - Progressive Web App with offline capability
   - Client-side caching of audio files

3. **Android:**
   - Local database (Room) for user history
   - Offline song access
   - Background workers for analysis

## Security Notes

**Current Implementation:**
- No authentication
- No file type validation beyond extension
- No rate limiting
- Local file access

**For Production:**
- JWT/OAuth authentication
- File type validation (magic bytes)
- Rate limiting per user
- Sanitize file uploads
- HTTPS/TLS
- Input validation on all endpoints
- CORS configuration (currently allows all)

## Testing Strategy

**Unit Tests (Not Implemented):**
```python
# Test voice classification with known inputs
test_soprano_classification()
test_pitch_detection_accuracy()
test_separation_quality()

# Test API endpoints
test_upload_endpoint()
test_separation_endpoint()
test_voice_analysis_endpoint()
```

**Integration Tests:**
- Full flow: upload → separate → analyze
- Multiple concurrent uploads
- Large file handling

**Manual Testing (Implemented as test_demo.py):**
- Voice analysis on synthetic signal
- Backend connectivity check
- Demo file creation
- API integration test

## Future Enhancements (Prioritized)

**High Priority:**
1. Trained voice classification model
   - Improves accuracy beyond frequency ranges
   - Handles edge cases (baritone vs bass)

2. Scoring system
   - Compare user pitch to original vocal
   - Calculate accuracy %
   - Provide note-by-note feedback

3. Real-time pitch display
   - Show target and user pitch on graph
   - Visual feedback while singing

**Medium Priority:**
4. Lyrics display
   - Sync lyrics to instrumental
   - Karaoke-style display

5. Performance history
   - Save recordings and results
   - Track improvement over time
   - Social sharing

**Low Priority:**
6. Advanced voice features
   - Vibrato detection
   - Breath detection
   - Emotion analysis

7. Recommendation engine
   - Suggest songs by voice type
   - Difficulty ratings
