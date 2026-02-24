# Quick Start Guide - Karaoke Application

## 5-Minute Setup

### Prerequisites
- Python 3.8+ installed
- pip package manager
- ~2GB free disk space (for Demucs model)

### Fastest Option (Docker)

```bash
# From repository root
docker compose up --build
```

- Web Portal: `http://localhost:8000`
- Backend API: `http://localhost:5001/api/health`

### Step 1: Install Backend Dependencies (2 min)

```bash
cd backend
pip install -r requirements.txt
```

This installs:
- Flask (web server)
- Librosa (audio analysis)
- Demucs (source separation)
- Torch (ML framework)

### Step 2: Start Backend Server (30 sec)

```bash
cd backend
python run.py
```

You should see:
```
 * Running on http://[::]:5001
 * Press CTRL+C to quit
```

**Keep this terminal open.**

### Step 3: Open Web Portal (30 sec)

In a new terminal:

```bash
# Option A: Open directly
open web-portal/index.html

# Option B: Use local server
cd web-portal
python -m http.server 8000
# Then open http://localhost:8000
```

You should see the purple karaoke portal UI.

### Step 4: Test the System (2 min)

**Without leaving the browser:**

1. Open "Account" tab
2. Create account (username + PIN) or log in
3. Click "Upload Song" tab
4. Enter:
   - Title: "Test Song"
   - Artist: "Test Artist"
5. Select any MP3 or WAV file from your computer
6. Click "Upload Song"
   - Should see green upload+separation success message

7. Click "Manage Songs" tab
   - Song should appear in list
   - Separation runs automatically after upload
   - After 30-60 seconds, status shows "✓ Separated"

**Done!** The core system is working.

---

## Testing Voice Analysis (Bonus)

```bash
# In a third terminal, test voice analysis
python test_demo.py
```

This runs a full integration test:
- ✓ Creates a synthetic voice recording
- ✓ Tests pitch detection accuracy
- ✓ Tests voice classification
- ✓ Uploads test file to backend
- ✓ Tests source separation
- ✓ Lists all songs on server

Expected output:
```
============================================================
Testing Voice Analysis (Offline)
============================================================

Test Voice File: /tmp/test_voice.wav
Status: success

Results:
  Voice Type: SOPRANO
  Confidence: 89.5%
  Lowest Note: C4 (262 Hz)
  Highest Note: C6 (1047 Hz)
  Pitch Range: 785 Hz

Voice Type Scores:
  soprano: 89.5%
  alto: 34.2%
  tenor: 12.1%
  bass: 5.3%
...
```

---

## Viewing Separated Audio Files

After separation, audio files are stored in:

```
backend/separated/
├── {song-id}_vocal.wav
└── {song-id}_instrumental.wav
```

You can:
- Play in media player
- Use for further processing
- Download to mobile device

---

## Android App Testing (Optional)

### If you have Android SDK installed:

```bash
cd android-app

# Build APK
mvn clean install

# Or with Android Studio:
# 1. Open android-app in Android Studio
# 2. Build > Build Bundle(s) / APK(s)
# 3. Run on emulator or device
```

### Network Configuration:
- **Emulator:** Backend at `10.0.2.2:5001` (already configured)
- **Real Device:** Change ApiClient to use your machine's IP:
  ```kotlin
  private val baseUrl: String = "http://YOUR_IP:5001/api"
  ```

---

## Troubleshooting

### Issue: "Cannot connect to backend"
```
✗ Backend API is running! 
  Make sure to run: cd backend && python run.py
```

**Solution:** Start the backend first
```bash
cd backend && python run.py
```

### Issue: "Permission denied" on macOS/Linux
```bash
# Make run.py executable
chmod +x backend/run.py

# Or run explicitly with python
python backend/run.py
```

### Issue: "Port 5001 already in use"
```bash
# Find what's using port 5001
lsof -i :5001

# Kill it
kill -9 <PID>

# Or use different port
python -c "from app import create_app; app = create_app(); app.run(port=5001)"
```

### Issue: "Demucs model download fails"
```
# Download model manually
python -c "from demucs.pretrained import get_model; get_model('htdemucs')"
```

### Issue: Large file upload hangs
- Default limit is 500 MB
- Edit in `backend/app/__init__.py`:
  ```python
  app.config['MAX_CONTENT_LENGTH'] = 1000 * 1024 * 1024  # 1 GB
  ```

---

## File Locations

```
karaoke/
├── backend/run.py ..................... Start here first!
├── web-portal/index.html .............. Open in browser
├── android-app/ ....................... Optional: mobile testing
├── backend/uploads/ ................... Stores original song files
├── backend/separated/ ................. Stores vocal + instrumental stems
├── backend/songs.json ................. Song metadata database
├── README.md .......................... Full documentation
└── ARCHITECTURE.md .................... Technical deep dive
```

---

## Example Workflow

### Complete Demo (10 minutes)

1. **Start Backend** (Terminal 1)
   ```bash
   cd backend && python run.py
   ```

2. **Open Portal** (Terminal 2)
   ```bash
   open web-portal/index.html
   ```

3. **Upload Song**
   - Use any MP3/WAV file you have
   - Enter title and artist
   - Click Upload

4. **Wait for Separation**
   - Go to Manage Songs
   - Upload already triggered separation
   - Wait for ✓ Separated status

5. **Android Singing Flow**
   - Log in on Android with the same account
   - Start singing, use Pause/Resume as needed
   - Analysis auto-runs when playback ends
   - History is saved automatically per user

6. **Test Voice Analysis** (Terminal 3, optional)
   ```bash
   python test_demo.py
   ```

7. **View Results**
   - Web portal shows only your songs
   - Web history tab shows timestamp + song + analysis result
   - Backend/separated/ has vocal and instrumental files
   - Test script shows voice classification example

---

## What's Working

✅ Song upload with metadata
✅ Audio source separation (Demucs or frequency-based)
✅ Pitch detection (librosa pyin algorithm)
✅ Voice type classification (Soprano/Alto/Tenor/Bass)
✅ RESTful API for all operations
✅ Web portal UI for management
✅ Android app structure (ready to compile)

---

## Next Steps

1. **For Testing:** Run `python test_demo.py` to see end-to-end flow
2. **For Web:** Upload real songs and test separation quality
3. **For Mobile:** Build Android app if you have SDK
4. **For Enhancement:** See ARCHITECTURE.md for future improvements

---

## Need Help?

- **API Documentation:** Check `backend/app/routes.py` docstrings
- **Voice Analysis Details:** See `backend/app/voice_analysis.py`
- **Source Separation:** See `backend/app/separation.py`
- **Architecture Overview:** See `ARCHITECTURE.md`
- **Full README:** See `README.md`

Enjoy your karaoke! 🎤🎵
