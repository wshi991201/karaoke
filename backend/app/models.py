import json
import os
from datetime import datetime

# Simple file-based storage for demo (can be replaced with database)
SONGS_DB_FILE = os.path.join(os.path.dirname(__file__), '..', 'songs.json')

class Song:
    def __init__(self, title, artist, duration=0, original_file=None, vocal_file=None, 
                 instrumental_file=None, separated=False, song_id=None):
        self.id = song_id or str(int(datetime.now().timestamp() * 1000))
        self.title = title
        self.artist = artist
        self.duration = duration
        self.original_file = original_file
        self.vocal_file = vocal_file
        self.instrumental_file = instrumental_file
        self.separated = separated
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
            song_id=data['id']
        )
        song.created_at = data.get('created_at', song.created_at)
        return song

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
    def load_songs():
        if not os.path.exists(SONGS_DB_FILE):
            return {}
        
        try:
            with open(SONGS_DB_FILE, 'r') as f:
                data = json.load(f)
                return data
        except Exception:
            return {}
    
    @staticmethod
    def save_songs(songs_dict):
        os.makedirs(os.path.dirname(SONGS_DB_FILE), exist_ok=True)
        temp_file = SONGS_DB_FILE + '.tmp'
        with open(temp_file, 'w') as f:
            json.dump(songs_dict, f, indent=2)
        os.replace(temp_file, SONGS_DB_FILE)
    
    @staticmethod
    def get_all_songs():
        songs_data = Database.load_songs()
        songs = [Song.from_dict(data) for data in songs_data.values()]
        songs.sort(key=lambda song: Database._parse_created_at(song.created_at), reverse=True)
        return songs
    
    @staticmethod
    def get_song(song_id):
        songs_data = Database.load_songs()
        if song_id in songs_data:
            return Song.from_dict(songs_data[song_id])
        return None
    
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
