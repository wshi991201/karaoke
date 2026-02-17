"""
Audio source separation using Demucs model
"""
import os
import torch
import librosa
import soundfile as sf
import numpy as np
from pathlib import Path

def separate_audio(input_path, song_id, output_folder):
    """
    Separate vocals from instrumentals using Demucs
    
    Args:
        input_path: Path to input audio file
        song_id: ID of the song for naming output files
        output_folder: Folder to save separated files
    
    Returns:
        (vocal_filename, instrumental_filename)
    """
    try:
        # Import demucs
        from demucs.pretrained import get_model
        from demucs.apply import apply_model
        
        print(f"Loading Demucs model...")
        model_name = os.getenv('DEMUCS_MODEL', 'htdemucs')
        model = get_model(model_name)
        # Default to CPU because MPS currently fails on some FFT ops in Demucs.
        # Override with DEMUCS_DEVICE if you want to force another device.
        device = os.getenv('DEMUCS_DEVICE', 'cpu')
        model = model.to(device)
        print(f"Using device: {device}, model: {model_name}")
        
        print(f"Loading audio from {input_path}...")
        # Load audio
        waveform, sr = librosa.load(input_path, sr=44100, mono=False)
        
        # Convert to tensor and ensure correct shape
        if waveform.ndim == 1:
            waveform = np.expand_dims(waveform, axis=0)
        
        waveform_tensor = torch.from_numpy(waveform).float().to(device)
        if waveform_tensor.ndim == 2:
            waveform_tensor = waveform_tensor.unsqueeze(0)
        
        print(f"Separating audio...")
        # Apply model. Demucs expects shape (batch, channels, samples).
        with torch.no_grad():
            sources = apply_model(model, waveform_tensor)

        # Some demucs versions return (batch, sources, channels, samples).
        if sources.ndim == 4:
            sources = sources[0]
        
        # Map stems by name to avoid accidental vocal/instrument swap.
        source_names = list(getattr(model, 'sources', []))
        print(f"Demucs source order: {source_names}")
        if 'vocals' in source_names:
            vocals_idx = source_names.index('vocals')
        else:
            # Safe fallback for unusual model metadata.
            vocals_idx = 0

        vocals = sources[vocals_idx].cpu().numpy()

        # Instrumental is all non-vocal stems combined.
        instrumental_tensor = None
        for idx in range(sources.shape[0]):
            if idx == vocals_idx:
                continue
            instrumental_tensor = sources[idx] if instrumental_tensor is None else instrumental_tensor + sources[idx]
        instrumental = instrumental_tensor.cpu().numpy()
        
        # Save separated files
        vocal_file = f"{song_id}_vocal.wav"
        instrumental_file = f"{song_id}_instrumental.wav"
        
        vocal_path = os.path.join(output_folder, vocal_file)
        instrumental_path = os.path.join(output_folder, instrumental_file)
        
        print(f"Saving vocals to {vocal_path}...")
        sf.write(vocal_path, vocals.T, sr)
        
        print(f"Saving instrumental to {instrumental_path}...")
        sf.write(instrumental_path, instrumental.T, sr)
        
        print("Separation complete!")
        return vocal_file, instrumental_file

    except ImportError:
        print("Demucs not available, using simple approach")
        return simple_separation(input_path, song_id, output_folder)
    except Exception as e:
        # If demucs fails at runtime, fall back instead of returning 500.
        print(f"Demucs separation failed ({e}), using simple approach")
        return simple_separation(input_path, song_id, output_folder)

def simple_separation(input_path, song_id, output_folder):
    """
    Fallback: Simple frequency-based separation
    High frequencies (vocals) vs Low frequencies (instrumental base)
    """
    print("Using simple frequency-based separation...")
    
    # Load audio
    waveform, sr = librosa.load(input_path, sr=44100, mono=True)
    
    # Apply high-pass filter for vocals
    vocal_file = f"{song_id}_vocal.wav"
    instrumental_file = f"{song_id}_instrumental.wav"
    
    vocal_path = os.path.join(output_folder, vocal_file)
    instrumental_path = os.path.join(output_folder, instrumental_file)
    
    # Simple approach: isolate frequency ranges
    # Vocals typically 80-400Hz fundamentals but with rich harmonics up to 8kHz
    # Use librosa's S-transform-like approach
    
    S = librosa.stft(waveform)
    magnitude = np.abs(S)
    phase = np.angle(S)
    
    # High-pass for vocals (keeping 1000Hz and above)
    freqs = librosa.fft_frequencies(sr=sr, n_fft=S.shape[0]*2-2)
    vocal_mask = freqs > 1000
    vocal_mag = magnitude.copy()
    vocal_mag[~vocal_mask] *= 0.3
    
    # Low-pass for instrumental (keeping below 1500Hz and boosting)
    instrumental_mask = freqs < 1500
    instrumental_mag = magnitude.copy()
    instrumental_mag[instrumental_mask] *= 1.2
    
    # Reconstruct
    vocal_stft = vocal_mag * np.exp(1j * phase)
    instrumental_stft = instrumental_mag * np.exp(1j * phase)
    
    vocals = librosa.istft(vocal_stft)
    instrumentals = librosa.istft(instrumental_stft)
    
    # Normalize
    vocals = vocals / (np.max(np.abs(vocals)) + 1e-6)
    instrumentals = instrumentals / (np.max(np.abs(instrumentals)) + 1e-6)
    
    # Save
    sf.write(vocal_path, vocals, sr)
    sf.write(instrumental_path, instrumentals, sr)
    
    return vocal_file, instrumental_file
