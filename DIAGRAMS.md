# Karaoke System - Complete Architecture Diagram

## System Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         KARAOKE APPLICATION SYSTEM                          │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────────────────┐         ┌──────────────────────┐                │
│  │   Web Portal         │         │   Android App        │                │
│  │   (Browser)          │         │   (Mobile Device)    │                │
│  │                      │         │                      │                │
│  │  ┌─ Upload Tab     │         │  ┌─ Song Browser   │                │
│  │  ├─ Manage Tab     │         │  └─ Singing Screen  │                │
│  │  └─ File Forms     │         │                      │                │
│  │                      │         │  • Record Voice      │                │
│  │  HTML/JS/CSS        │         │  • Analyze Results   │                │
│  │  No build needed     │         │  • Volume Control    │                │
│  └──────────────┬───────┘         └──────────────┬───────┘                │
│                 │                                │                        │
│                 │ HTTP (JSON)                    │ HTTP (JSON)            │
│                 │                                │                        │
│  ┌──────────────▼────────────────────────────────▼──────────────────┐    │
│  │                                                                  │    │
│  │             BACKEND API - Flask (Python)                        │    │
│  │             Running on: http://localhost:5000                   │    │
│  │                                                                  │    │
│  │  ┌────────────────────────────────────────────────────────┐    │    │
│  │  │            REST API Endpoints (12 total)              │    │    │
│  │  │                                                        │    │    │
│  │  │  Song Management:                                     │    │    │
│  │  │  ├─ POST   /api/songs              (Upload)           │    │    │
│  │  │  ├─ GET    /api/songs              (List)             │    │    │
│  │  │  ├─ GET    /api/songs/<id>         (Details)          │    │    │
│  │  │  └─ DELETE /api/songs/<id>/delete  (Remove)           │    │    │
│  │  │                                                        │    │    │
│  │  │  Audio Processing:                                    │    │    │
│  │  │  ├─ POST   /api/songs/<id>/separate (Separate)       │    │    │
│  │  │  ├─ GET    /api/songs/<id>/instrumental (Stream)      │    │    │
│  │  │  └─ GET    /api/songs/<id>/vocal (Stream)             │    │    │
│  │  │                                                        │    │    │
│  │  │  Voice Analysis:                                      │    │    │
│  │  │  └─ POST   /api/voice/analyze      (Classify)         │    │    │
│  │  └────────────────────────────────────────────────────────┘    │    │
│  │                                                                  │    │
│  │  ┌──────────────────┐  ┌──────────────────┐                    │    │
│  │  │   Data Layer     │  │  Processing      │                    │    │
│  │  │                  │  │  Modules         │                    │    │
│  │  │ ┌──────────────┐ │  │                  │                    │    │
│  │  │ │ songs.json   │ │  │ ┌──────────────┐ │                    │    │
│  │  │ │ (Database)   │ │  │ │ separation   │ │                    │    │
│  │  │ └──────────────┘ │  │ │ .py          │ │                    │    │
│  │  │                  │  │ │              │ │                    │    │
│  │  │ Models:          │  │ │ • Demucs     │ │                    │    │
│  │  │ • Song           │  │ │ • Frequency  │ │                    │    │
│  │  │ • Database       │  │ │   Based      │ │                    │    │
│  │  │                  │  │ └──────────────┘ │                    │    │
│  │  │ (Python Classes) │  │                  │                    │    │
│  │  │                  │  │ ┌──────────────┐ │                    │    │
│  │  └──────────────────┘  │ │voice_analysis│ │                    │    │
│  │                         │ │.py           │ │                    │    │
│  │                         │ │              │ │                    │    │
│  │                         │ │ • Pitch      │ │                    │    │
│  │                         │ │   Detection  │ │                    │    │
│  │                         │ │ • Voice      │ │                    │    │
│  │                         │ │   Classif.   │ │                    │    │
│  │                         │ └──────────────┘ │                    │    │
│  │                         └──────────────────┘                    │    │
│  │                                                                  │    │
│  └──────────────────────────────────────────────────────────────┘    │
│                         │                                            │
│                         ├─────────────────────┬──────────────────┐   │
│                         │                     │                  │   │
│      ┌──────────────────▼──┐  ┌──────────────▼─────┐  ┌────────▼──┐ │
│      │   Audio Files       │  │  Deep Learning     │  │ Python    │ │
│      │   Storage           │  │  Models            │  │ Libraries │ │
│      │                     │  │                    │  │           │ │
│      │ backend/            │  │ ┌────────────────┐ │  │           │ │
│      │ ├─uploads/          │  │ │ Demucs         │ │  │ Librosa   │ │
│      │ │ └─*.mp3          │  │ │ (Pre-trained)  │ │  │ SoundFile │ │
│      │ │   └─ Original    │  │ │                │ │  │ PyTorch   │ │
│      │ │     audio        │  │ │ Outputs:       │ │  │           │ │
│      │ │                  │  │ │ • Vocals       │ │  │ Used for: │ │
│      │ └─separated/       │  │ │ • Drums        │ │  │ • Audio   │ │
│      │   ├─*_vocal.wav    │  │ │ • Bass         │ │  │   I/O     │ │
│      │   └─*_instr.wav    │  │ │ • Other        │ │  │ • Pitch   │ │
│      │                     │  │ └────────────────┘ │  │   detect  │ │
│      │ (44.1 kHz, mono)   │  │                    │  │ • Resampl│ │
│      └─────────────────────┘  └────────────────────┘  └──────────┘ │
│                                                                      │
└──────────────────────────────────────────────────────────────────────────┘
```

## Data Flow - Upload to Singing

```
USER UPLOADS SONG (Web Portal)
        │
        ▼
    ┌─────────────────────────────┐
    │ Upload Form                 │
    │ • Title input               │
    │ • Artist input              │
    │ • File picker               │
    │ • Submit button             │
    └────────────┬────────────────┘
                 │
                 ▼ FormData
    ┌─────────────────────────────────────────┐
    │ POST /api/songs                         │
    │ └─> Backend receives file                │
    │     • Save to backend/uploads/          │
    │     • Extract duration with librosa     │
    │     • Create Song record in JSON DB     │
    │     • Return song with ID               │
    └────────────┬────────────────────────────┘
                 │
                 ▼
    ┌─────────────────────────────────────────┐
    │ Web Portal displays:                    │
    │ "Song uploaded successfully!"           │
    │ Status: Pending → Ready to separate    │
    └────────────┬────────────────────────────┘
                 │
                 │ [User clicks "Separate Audio"]
                 │
                 ▼
    ┌──────────────────────────────────────┐
    │ POST /api/songs/<id>/separate        │
    │ └─> Backend receives request          │
    │     • Load original audio            │
    │     • Apply Demucs model             │
    │     • (Takes 30-60 seconds)          │
    │     • Separates to 4 stems           │
    │     • Recombine for instrumental    │
    │     • Save _vocal.wav and           │
    │       _instrumental.wav              │
    └────────────┬─────────────────────────┘
                 │
                 ▼
    ┌──────────────────────────────────────┐
    │ Web Portal displays:                 │
    │ "✓ Separated - Ready for singing"   │
    │ Shows song in "Manage Songs" tab    │
    └────────────┬─────────────────────────┘
                 │
                 │ [User opens Android app]
                 │
                 ▼
    ┌───────────────────────────────────────┐
    │ GET /api/songs                        │
    │ └─> Android displays list             │
    │     of available songs               │
    └────────────┬──────────────────────────┘
                 │
                 │ [User selects song]
                 │
                 ▼
    ┌───────────────────────────────────────┐
    │ SingingActivity Opens                │
    │ GET /api/songs/<id>                   │
    │ └─> Load metadata                     │
    │     Start playing:                    │
    │     • GET .../instrumental (Stream)   │
    │     • GET .../vocal (Stream)          │
    │     • Both play simultaneously        │
    └────────────┬──────────────────────────┘
                 │
                 │ [User adjusts volume balance]
                 │
                 ▼
    ┌───────────────────────────────────────┐
    │ SeekBar Updates                       │
    │ • Left: 100% instrumental, 0% vocal  │
    │ • Right: 0% instrumental, 100% vocal │
    │ • Middle: 50/50 mix                  │
    └────────────┬──────────────────────────┘
                 │
                 │ [User clicks "Start Singing"]
                 │
                 ▼
    ┌───────────────────────────────────────┐
    │ AudioRecord Starts                    │
    │ • Captures microphone input           │
    │ • Writes to WAV buffer                │
    │ • User sings along                    │
    └────────────┬──────────────────────────┘
                 │
                 │ [User clicks "Stop & Analyze"]
                 │
                 ▼
    ┌───────────────────────────────────────┐
    │ AudioRecord Stops                     │
    │ • Flushes audio to temp file          │
    │ • Prepares multipart upload           │
    └────────────┬──────────────────────────┘
                 │
                 ▼
    ┌────────────────────────────────────────┐
    │ POST /api/voice/analyze                │
    │ └─> Backend:                           │
    │     • Load WAV file                    │
    │     • Detect pitch (pyin algorithm)   │
    │     • Extract valid pitches            │
    │     • Calculate: min, max, median     │
    │     • Classify voice type              │
    │     • Calculate confidence             │
    │     • Return results JSON              │
    └────────────┬───────────────────────────┘
                 │
                 ▼
    ┌────────────────────────────────────────┐
    │ Android Displays Results:              │
    │ ┌──────────────────────────────────┐  │
    │ │ 🎉 Performance Results           │  │
    │ │                                  │  │
    │ │ Voice Type: SOPRANO              │  │
    │ │ Confidence: 92.3%                │  │
    │ │                                  │  │
    │ │ Highest: C6 (1047 Hz)            │  │
    │ │ Lowest: C4 (262 Hz)              │  │
    │ │ Range: 785 Hz                    │  │
    │ └──────────────────────────────────┘  │
    └────────────────────────────────────────┘
```

## Voice Analysis Pipeline

```
VOICE RECORDING INPUT
        │
        ▼
    ┌──────────────────────────────┐
    │ Load Audio File (WAV)        │
    │ • Format: 16-bit PCM         │
    │ • Sample rate: 44100 Hz      │
    │ • Duration: 3-5 seconds      │
    │ • Mono or stereo (convert)   │
    └────────────┬─────────────────┘
                 │
                 ▼
    ┌──────────────────────────────┐
    │ Pitch Detection (pyin)       │
    │ • Probabilistic YIN algorithm│
    │ • Range: C2 (65 Hz) to       │
    │   C7 (2093 Hz)               │
    │ • Per-frame F0 contour       │
    │ • Voiced/unvoiced flag       │
    └────────────┬─────────────────┘
                 │
                 ▼
    ┌──────────────────────────────┐
    │ Extract Valid Pitches        │
    │ • Filter voiced frames only  │
    │ • Remove unvoiced/silence    │
    │ • Calculate statistics:      │
    │   - Minimum frequency        │
    │   - Maximum frequency        │
    │   - Median frequency         │
    │   - Mean frequency           │
    │   - Total voiced frames      │
    └────────────┬─────────────────┘
                 │
                 ▼
    ┌──────────────────────────────────────┐
    │ Score Voice Types                    │
    │                                      │
    │ For each of [Soprano, Alto, Tenor]:  │
    │ ├─ median_pitch_score =              │
    │ │  Overlap(median, typical_range)   │
    │ │                                    │
    │ ├─ range_score =                     │
    │ │  Fit(pitch_range, full_range)     │
    │ │                                    │
    │ └─ final_score =                     │
    │    0.7 * median + 0.3 * range       │
    │                                      │
    │ Score mapping:                       │
    │ Soprano: (262-1047 Hz)              │
    │ Alto: (196-698 Hz)                  │
    │ Tenor: (147-494 Hz)                 │
    │ Bass: (82-349 Hz)                   │
    └────────────┬──────────────────────────┘
                 │
                 ▼
    ┌──────────────────────────────┐
    │ Select Best Match            │
    │ • Highest score wins         │
    │ • Confidence = score value   │
    │ • Convert notes to names     │
    └────────────┬─────────────────┘
                 │
                 ▼
    ┌──────────────────────────────┐
    │ Format Results               │
    │ {                            │
    │   "voice_type": "soprano",   │
    │   "confidence": 0.923,       │
    │   "highest_note": "C6",      │
    │   "highest_freq": 1047,      │
    │   "lowest_note": "C4",       │
    │   "lowest_freq": 262,        │
    │   "pitch_range": 785,        │
    │   "scores": {                │
    │     "soprano": 0.923,        │
    │     "alto": 0.345,           │
    │     "tenor": 0.082,          │
    │     "bass": 0.021            │
    │   }                          │
    │ }                            │
    └────────────┬─────────────────┘
                 │
                 ▼
    RETURN TO ANDROID APP
```

## Source Separation Pipeline

```
ORIGINAL AUDIO INPUT
        │
        ▼
    ┌──────────────────────────────┐
    │ Load Audio File              │
    │ • Format: MP3, WAV, FLAC     │
    │ • Resample to 44.1 kHz       │
    │ • Convert to mono            │
    │ • Load into memory           │
    └────────────┬─────────────────┘
                 │
                 ▼
         ┌───────────────┐
         │ Demucs        │
         │ Available?    │
         └───────┬───┬───┘
                Yes│  │No
                  │  │
    ┌─────────────▼┐ │  ┌──────────────────────┐
    │   Demucs     │ │  │  Frequency-Based     │
    │   Model      │ │  │  Separation          │
    │              │ │  │                      │
    │ • Load pre-  │ │  │ • STFT of signal    │
    │   trained    │ │  │ • High-pass filter  │
    │   weights    │ │  │   (>1000 Hz)        │
    │              │ │  │ • Low-pass filter   │
    │ • Input:     │ │  │   (<1500 Hz)        │
    │   waveform   │ │  │ • Inverse STFT      │
    │              │ │  │                      │
    │ • Process:   │ │  └──────────┬───────────┘
    │   CNN        │ │             │
    │   inference  │ │             │
    │   (~30 sec)  │ │             │
    │              │ │             │
    │ • Output:    │ │             │
    │   4 stems    │ │             │
    │   ├─ Vocals  │ │             │
    │   ├─ Drums   │ │             │
    │   ├─ Bass    │ │             │
    │   └─ Other   │ │             │
    └─────────────┬┘ │             │
                  │  │             │
                  └──┴─────────┬───┘
                               │
                    ┌──────────▼───────────┐
                    │  Recombine Stems    │
                    │                     │
                    │ Vocal Track:        │
                    │ = Vocals            │
                    │                     │
                    │ Instrumental:       │
                    │ = Drums + Bass +    │
                    │   Other (resum)    │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │  Normalize Audio     │
                    │ • Prevent clipping   │
                    │ • Consistent level   │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────────┐
                    │  Save WAV Files          │
                    │ • {id}_vocal.wav         │
                    │ • {id}_instrumental.wav  │
                    │ • 44.1 kHz, 16-bit, mono│
                    │ • Location: backend/     │
                    │   separated/             │
                    └──────────┬───────────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │  Return Filenames    │
                    │ • vocal_file         │
                    │ • instrumental_file  │
                    │ • Success status     │
                    └──────────────────────┘
```

## Component Communication

```
WEB PORTAL                          ANDROID APP
    ┃                                   ┃
    ┃ HTTP Request                      ┃
    ┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┃
                    │
                    │ Flask API Handler
                    │ (routes.py)
                    ▼
        ┌─────────────────────────┐
        │  Request Processing     │
        ├─────────────────────────┤
        │  • Validate input       │
        │  • Check permissions    │
        │  • Extract parameters   │
        └────────┬────────────────┘
                 │
        ┌────────▼────────┐
        │ Route Handler   │
        ├─────────────────┤
        │ • models.py     │ ◄─── Data access
        │ • separation.py │ ◄─── Audio processing
        │ • voice_        │ ◄─── Analysis
        │   analysis.py   │
        └────────┬────────┘
                 │
        ┌────────▼────────────────┐
        │  Response Generation    │
        │  • Serialize JSON       │
        │  • Set status codes     │
        │  • Add headers          │
        └────────┬─────────────────┘
                 │
    HTTP Response
    ┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛
    ┃                                   ┃
    ▼                                   ▼
WEB PORTAL                          ANDROID APP
(Update display)                  (Update UI)
```

---

This architecture diagram shows how all components work together to deliver a complete karaoke experience: from song upload through source separation to voice analysis and results display.
