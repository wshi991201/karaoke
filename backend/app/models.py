import json
import os
import errno
from datetime import datetime

# Simple file-based storage for demo (can be replaced with database)
SONGS_DB_FILE = os.path.join(os.path.dirname(__file__), '..', 'songs.json')
USERS_DB_FILE = os.path.join(os.path.dirname(__file__), '..', 'users.json')
HISTORY_DB_FILE = os.path.join(os.path.dirname(__file__), '..', 'history.json')

class Song:
    def __init__(self, title, artist, duration=0, original_file=None, vocal_file=None, 
                 instrumental_file=None, separated=False, song_id=None, user_id=None):
        self.id = song_id or str(int(datetime.now().timestamp() * 1000))
        self.title = title
        self.artist = artist
        self.duration = duration
        self.original_file = original_file
        self.vocal_file = vocal_file
        self.instrumental_file = instrumental_file
        self.separated = separated
        self.user_id = user_id
        self.created_at = datetime.now().isoformat()
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'artist': self.artist,
            'duration': self.duration,
            'original_file': self.original_file,
            'vocal_file': self.vocal_file,
            'instrumental_file': self.instrumental_file,
            'separated': self.separated,
            'user_id': self.user_id,
            'created_at': self.created_at
        }
    
    @staticmethod
    def from_dict(data):
        song = Song(
            title=data['title'],
            artist=data['artist'],
            duration=data.get('duration', 0),
            original_file=data.get('original_file'),
            vocal_file=data.get('vocal_file'),
            instrumental_file=data.get('instrumental_file'),
            separated=data.get('separated', False),
            user_id=data.get('user_id'),
            song_id=data['id']
        )
        song.created_at = data.get('created_at', song.created_at)
        return song

class User:
    def __init__(self, username, pin_hash, user_id=None, created_at=None):
        self.id = user_id or str(int(datetime.now().timestamp() * 1000))
        self.username = username
        self.pin_hash = pin_hash
        self.created_at = created_at or datetime.now().isoformat()

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'pin_hash': self.pin_hash,
            'created_at': self.created_at
        }

    @staticmethod
    def from_dict(data):
        return User(
            username=data['username'],
            pin_hash=data['pin_hash'],
            user_id=data['id'],
            created_at=data.get('created_at')
        )

class SingingHistory:
    def __init__(self, user_id, song_id, song_title, analysis_result,
                 entry_id=None, recorded_at=None):
        self.id = entry_id or str(int(datetime.now().timestamp() * 1000))
        self.user_id = user_id
        self.song_id = song_id
        self.song_title = song_title
        self.analysis_result = analysis_result or {}
        self.recorded_at = recorded_at or datetime.now().isoformat()

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'song_id': self.song_id,
            'song_title': self.song_title,
            'analysis_result': self.analysis_result,
            'recorded_at': self.recorded_at
        }

    @staticmethod
    def from_dict(data):
        return SingingHistory(
            user_id=data['user_id'],
            song_id=data['song_id'],
            song_title=data.get('song_title', ''),
            analysis_result=data.get('analysis_result', {}),
            entry_id=data['id'],
            recorded_at=data.get('recorded_at')
        )

class Database:
    @staticmethod
    def _parse_created_at(created_at_value):
        if not created_at_value:
            return datetime.min
        try:
            return datetime.fromisoformat(created_at_value)
        except Exception:
            return datetime.min

    @staticmethod
    def _load_json_file(path):
        if not os.path.exists(path):
            return {}
        try:
            with open(path, 'r') as f:
                return json.load(f)
        except Exception:
            return {}

    @staticmethod
    def _save_json_file(path, payload):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        temp_file = path + '.tmp'
        with open(temp_file, 'w') as f:
            json.dump(payload, f, indent=2)
        try:
            os.replace(temp_file, path)
        except OSError as exc:
            # Docker Desktop bind-mounted files can reject atomic replace with
            # "Device or resource busy" (Errno 16). Fall back to direct write.
            if getattr(exc, 'errno', None) != errno.EBUSY:
                raise
            with open(path, 'w') as f:
                json.dump(payload, f, indent=2)
            if os.path.exists(temp_file):
                os.remove(temp_file)

    @staticmethod
    def load_songs():
        return Database._load_json_file(SONGS_DB_FILE)

    @staticmethod
    def save_songs(songs_dict):
        Database._save_json_file(SONGS_DB_FILE, songs_dict)

    @staticmethod
    def load_users():
        return Database._load_json_file(USERS_DB_FILE)

    @staticmethod
    def save_users(users_dict):
        Database._save_json_file(USERS_DB_FILE, users_dict)

    @staticmethod
    def load_history():
        return Database._load_json_file(HISTORY_DB_FILE)

    @staticmethod
    def save_history(history_dict):
        Database._save_json_file(HISTORY_DB_FILE, history_dict)

    @staticmethod
    def get_all_songs(user_id=None):
        songs_data = Database.load_songs()
        songs = [Song.from_dict(data) for data in songs_data.values()]
        if user_id is not None:
            songs = [song for song in songs if song.user_id == user_id]
        songs.sort(key=lambda song: Database._parse_created_at(song.created_at), reverse=True)
        return songs
    
    @staticmethod
    def get_song(song_id):
        songs_data = Database.load_songs()
        if song_id in songs_data:
            return Song.from_dict(songs_data[song_id])
        return None

    @staticmethod
    def get_song_for_user(song_id, user_id):
        song = Database.get_song(song_id)
        if not song or song.user_id != user_id:
            return None
        return song
    
    @staticmethod
    def save_song(song):
        songs_data = Database.load_songs()
        songs_data[song.id] = song.to_dict()
        Database.save_songs(songs_data)
    
    @staticmethod
    def delete_song(song_id):
        songs_data = Database.load_songs()
        if song_id in songs_data:
            del songs_data[song_id]
            Database.save_songs(songs_data)

    @staticmethod
    def get_user_by_username(username):
        users_data = Database.load_users()
        for data in users_data.values():
            if data.get('username', '').lower() == username.lower():
                return User.from_dict(data)
        return None

    @staticmethod
    def get_user(user_id):
        users_data = Database.load_users()
        if user_id in users_data:
            return User.from_dict(users_data[user_id])
        return None

    @staticmethod
    def save_user(user):
        users_data = Database.load_users()
        users_data[user.id] = user.to_dict()
        Database.save_users(users_data)

    @staticmethod
    def get_history_for_user(user_id):
        history_data = Database.load_history()
        entries = [
            SingingHistory.from_dict(data)
            for data in history_data.values()
            if data.get('user_id') == user_id
        ]
        entries.sort(key=lambda item: Database._parse_created_at(item.recorded_at), reverse=True)
        return entries

    @staticmethod
    def save_history_entry(entry):
        history_data = Database.load_history()
        history_data[entry.id] = entry.to_dict()
        Database.save_history(history_data)
