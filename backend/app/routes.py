from functools import wraps
from flask import Blueprint, request, jsonify, current_app, send_file, g
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
import os
import librosa
from app.models import Song, User, SingingHistory, Database
from app.separation import separate_audio
from app.voice_analysis import analyze_vocal_file

api_bp = Blueprint('api', __name__)

ALLOWED_EXTENSIONS = {'mp3', 'wav', 'flac', 'm4a', 'aac'}
TOKEN_MAX_AGE_SECONDS = 60 * 60 * 24 * 7  # 7 days

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def _token_serializer():
    secret = current_app.config.get('SECRET_KEY') or os.getenv('APP_SECRET_KEY', 'karaoke-demo-secret')
    return URLSafeTimedSerializer(secret_key=secret, salt='karaoke-auth')

def _issue_token(user):
    return _token_serializer().dumps({'user_id': user.id, 'username': user.username})

def _read_bearer_token():
    auth_header = request.headers.get('Authorization', '')
    if not auth_header.startswith('Bearer '):
        return None
    return auth_header.split(' ', 1)[1].strip()

def _verify_token(token):
    if not token:
        return None
    try:
        payload = _token_serializer().loads(token, max_age=TOKEN_MAX_AGE_SECONDS)
    except (BadSignature, SignatureExpired):
        return None
    user_id = payload.get('user_id')
    if not user_id:
        return None
    return Database.get_user(user_id)

def require_auth(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        token = _read_bearer_token()
        user = _verify_token(token)
        if not user:
            return jsonify({'error': 'Unauthorized'}), 401
        g.current_user = user
        return view(*args, **kwargs)
    return wrapped

def _song_for_current_user(song_id):
    user = g.current_user
    return Database.get_song_for_user(song_id, user.id)

# ============== Authentication ==============

@api_bp.route('/auth/signup', methods=['POST'])
def signup():
    payload = request.get_json(silent=True) or {}
    username = (payload.get('username') or '').strip()
    pin = str(payload.get('pin') or '').strip()

    if not username or not pin:
        return jsonify({'error': 'Username and PIN are required'}), 400
    if len(pin) < 4:
        return jsonify({'error': 'PIN must be at least 4 digits'}), 400
    if Database.get_user_by_username(username):
        return jsonify({'error': 'Username already exists'}), 409

    user = User(username=username, pin_hash=generate_password_hash(pin))
    Database.save_user(user)
    token = _issue_token(user)
    return jsonify({
        'message': 'Account created',
        'token': token,
        'user': {'id': user.id, 'username': user.username}
    }), 201

@api_bp.route('/auth/login', methods=['POST'])
def login():
    payload = request.get_json(silent=True) or {}
    username = (payload.get('username') or '').strip()
    pin = str(payload.get('pin') or '').strip()

    if not username or not pin:
        return jsonify({'error': 'Username and PIN are required'}), 400

    user = Database.get_user_by_username(username)
    if not user or not check_password_hash(user.pin_hash, pin):
        return jsonify({'error': 'Invalid username or PIN'}), 401

    token = _issue_token(user)
    return jsonify({
        'message': 'Login successful',
        'token': token,
        'user': {'id': user.id, 'username': user.username}
    }), 200

# ============== Song Management ==============

@api_bp.route('/songs', methods=['GET'])
@require_auth
def get_songs():
    """Get all songs"""
    songs = Database.get_all_songs(g.current_user.id)
    query = request.args.get('q', '').strip().lower()
    if query:
        songs = [
            song for song in songs
            if query in (song.title or '').lower() or query in (song.artist or '').lower()
        ]
    return jsonify([song.to_dict() for song in songs])

@api_bp.route('/songs/<song_id>', methods=['GET'])
@require_auth
def get_song(song_id):
    """Get a specific song"""
    song = _song_for_current_user(song_id)
    if not song:
        return jsonify({'error': 'Song not found'}), 404
    return jsonify(song.to_dict())

@api_bp.route('/songs', methods=['POST'])
@require_auth
def upload_song():
    """Upload a new song and immediately run source separation"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'File type not allowed'}), 400
    
    # Get metadata
    title = request.form.get('title', 'Unknown')
    artist = request.form.get('artist', 'Unknown')
    
    try:
        # Save original file
        filename = secure_filename(f"{g.current_user.id}_{title}_{artist}_{int(os.times()[0]*1000)}.mp3")
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Get duration
        try:
            duration = librosa.get_duration(filename=filepath)
        except:
            duration = 0
        
        # Create song record
        song = Song(
            title=title,
            artist=artist,
            duration=duration,
            original_file=filename,
            user_id=g.current_user.id
        )
        Database.save_song(song)

        # Automatically separate right after upload so no manual trigger is needed.
        vocal_file, instrumental_file = separate_audio(
            filepath,
            song.id,
            current_app.config['SEPARATED_FOLDER']
        )

        song.vocal_file = vocal_file
        song.instrumental_file = instrumental_file
        song.separated = True
        Database.save_song(song)

        return jsonify({
            'message': 'Song uploaded and separated successfully',
            'song': song.to_dict()
        }), 201
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/songs/<song_id>/separate', methods=['POST'])
@require_auth
def start_separation(song_id):
    """Trigger source separation for a song"""
    song = _song_for_current_user(song_id)
    if not song:
        return jsonify({'error': 'Song not found'}), 404
    
    if not song.original_file:
        return jsonify({'error': 'Song has no original file'}), 400
    
    try:
        original_path = os.path.join(current_app.config['UPLOAD_FOLDER'], song.original_file)
        
        if not os.path.exists(original_path):
            return jsonify({'error': 'Original file not found'}), 404
        
        # Perform separation
        vocal_file, instrumental_file = separate_audio(
            original_path,
            song_id,
            current_app.config['SEPARATED_FOLDER']
        )
        
        # Update song record
        song.vocal_file = vocal_file
        song.instrumental_file = instrumental_file
        song.separated = True
        Database.save_song(song)
        
        return jsonify({
            'message': 'Separation completed',
            'song': song.to_dict()
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Separation failed: {str(e)}'}), 500

@api_bp.route('/songs/<song_id>/delete', methods=['DELETE'])
@require_auth
def delete_song(song_id):
    """Delete a song"""
    song = _song_for_current_user(song_id)
    if not song:
        return jsonify({'error': 'Song not found'}), 404
    
    # Delete files
    if song.original_file:
        original_path = os.path.join(current_app.config['UPLOAD_FOLDER'], song.original_file)
        if os.path.exists(original_path):
            os.remove(original_path)
    
    if song.vocal_file:
        vocal_path = os.path.join(current_app.config['SEPARATED_FOLDER'], song.vocal_file)
        if os.path.exists(vocal_path):
            os.remove(vocal_path)
    
    if song.instrumental_file:
        instrumental_path = os.path.join(current_app.config['SEPARATED_FOLDER'], song.instrumental_file)
        if os.path.exists(instrumental_path):
            os.remove(instrumental_path)
    
    Database.delete_song(song_id)
    return jsonify({'message': 'Song deleted'}), 200

# ============== Audio Playback ==============

@api_bp.route('/songs/<song_id>/instrumental', methods=['GET'])
@require_auth
def get_instrumental(song_id):
    """Get instrumental audio file"""
    song = _song_for_current_user(song_id)
    if not song or not song.instrumental_file:
        return jsonify({'error': 'Instrumental not found'}), 404
    
    filepath = os.path.join(current_app.config['SEPARATED_FOLDER'], song.instrumental_file)
    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found'}), 404
    
    return send_file(filepath, mimetype='audio/mpeg')

@api_bp.route('/songs/<song_id>/vocal', methods=['GET'])
@require_auth
def get_vocal(song_id):
    """Get vocal audio file"""
    song = _song_for_current_user(song_id)
    if not song or not song.vocal_file:
        return jsonify({'error': 'Vocal not found'}), 404
    
    filepath = os.path.join(current_app.config['SEPARATED_FOLDER'], song.vocal_file)
    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found'}), 404
    
    return send_file(filepath, mimetype='audio/mpeg')

# ============== Voice Analysis ==============

@api_bp.route('/voice/analyze', methods=['POST'])
@require_auth
def analyze_voice():
    """Analyze recorded voice and classify voice type"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    
    try:
        # Save temporarily
        temp_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'temp_vocal.wav')
        file.save(temp_path)
        
        # Analyze
        analysis = analyze_vocal_file(temp_path)
        
        # Clean up
        if os.path.exists(temp_path):
            os.remove(temp_path)
        
        return jsonify(analysis), 200
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ============== Singing History ==============

@api_bp.route('/history', methods=['POST'])
@require_auth
def create_history_entry():
    payload = request.get_json(silent=True) or {}
    song_id = (payload.get('song_id') or '').strip()
    analysis_result = payload.get('analysis_result') or {}
    recorded_at = payload.get('recorded_at')

    if not song_id:
        return jsonify({'error': 'song_id is required'}), 400

    song = _song_for_current_user(song_id)
    if not song:
        return jsonify({'error': 'Song not found'}), 404

    entry = SingingHistory(
        user_id=g.current_user.id,
        song_id=song.id,
        song_title=song.title,
        analysis_result=analysis_result,
        recorded_at=recorded_at
    )
    Database.save_history_entry(entry)
    return jsonify({'message': 'History saved', 'entry': entry.to_dict()}), 201

@api_bp.route('/history', methods=['GET'])
@require_auth
def get_history():
    entries = Database.get_history_for_user(g.current_user.id)
    return jsonify([entry.to_dict() for entry in entries]), 200

@api_bp.route('/health', methods=['GET'])
def health():
    """Health check"""
    return jsonify({'status': 'ok'}), 200
