from flask import Blueprint, request, jsonify, current_app, send_file
from werkzeug.utils import secure_filename
import os
import librosa
from app.models import Song, Database
from app.separation import separate_audio
from app.voice_analysis import analyze_vocal_file

api_bp = Blueprint('api', __name__)

ALLOWED_EXTENSIONS = {'mp3', 'wav', 'flac', 'm4a', 'aac'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ============== Song Management ==============

@api_bp.route('/songs', methods=['GET'])
def get_songs():
    """Get all songs"""
    songs = Database.get_all_songs()
    query = request.args.get('q', '').strip().lower()
    if query:
        songs = [
            song for song in songs
            if query in (song.title or '').lower() or query in (song.artist or '').lower()
        ]
    return jsonify([song.to_dict() for song in songs])

@api_bp.route('/songs/<song_id>', methods=['GET'])
def get_song(song_id):
    """Get a specific song"""
    song = Database.get_song(song_id)
    if not song:
        return jsonify({'error': 'Song not found'}), 404
    return jsonify(song.to_dict())

@api_bp.route('/songs', methods=['POST'])
def upload_song():
    """Upload a new song and save metadata"""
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
        filename = secure_filename(f"{title}_{artist}_{int(os.times()[0]*1000)}.mp3")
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
            original_file=filename
        )
        Database.save_song(song)
        
        return jsonify({
            'message': 'Song uploaded successfully',
            'song': song.to_dict()
        }), 201
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@api_bp.route('/songs/<song_id>/separate', methods=['POST'])
def start_separation(song_id):
    """Trigger source separation for a song"""
    song = Database.get_song(song_id)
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
def delete_song(song_id):
    """Delete a song"""
    song = Database.get_song(song_id)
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
def get_instrumental(song_id):
    """Get instrumental audio file"""
    song = Database.get_song(song_id)
    if not song or not song.instrumental_file:
        return jsonify({'error': 'Instrumental not found'}), 404
    
    filepath = os.path.join(current_app.config['SEPARATED_FOLDER'], song.instrumental_file)
    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found'}), 404
    
    return send_file(filepath, mimetype='audio/mpeg')

@api_bp.route('/songs/<song_id>/vocal', methods=['GET'])
def get_vocal(song_id):
    """Get vocal audio file"""
    song = Database.get_song(song_id)
    if not song or not song.vocal_file:
        return jsonify({'error': 'Vocal not found'}), 404
    
    filepath = os.path.join(current_app.config['SEPARATED_FOLDER'], song.vocal_file)
    if not os.path.exists(filepath):
        return jsonify({'error': 'File not found'}), 404
    
    return send_file(filepath, mimetype='audio/mpeg')

# ============== Voice Analysis ==============

@api_bp.route('/voice/analyze', methods=['POST'])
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

@api_bp.route('/health', methods=['GET'])
def health():
    """Health check"""
    return jsonify({'status': 'ok'}), 200
