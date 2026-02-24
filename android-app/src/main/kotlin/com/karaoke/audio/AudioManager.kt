package com.karaoke.audio

import android.content.Context
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioManager
import android.media.AudioRecord
import android.media.MediaPlayer
import android.media.MediaRecorder
import android.Manifest
import android.net.Uri
import android.util.Log
import androidx.core.app.ActivityCompat
import android.content.pm.PackageManager
import java.io.File
import java.io.FileOutputStream
import java.io.RandomAccessFile
import java.util.concurrent.atomic.AtomicBoolean

class AudioManager(private val context: Context) {
    private var instrumentalPlayer: MediaPlayer? = null
    private var vocalPlayer: MediaPlayer? = null
    private var audioRecord: AudioRecord? = null
    private val isRecording = AtomicBoolean(false)
    private var recordingThread: Thread? = null
    private var instrumentalPausedPositionMs: Int = 0
    private var vocalPausedPositionMs: Int = 0
    private var instrumentalPrepared: Boolean = false
    private var vocalPrepared: Boolean = false
    private var playWhenPrepared: Boolean = false
    var onPlaybackComplete: (() -> Unit)? = null
    private var completionNotified: Boolean = false
    
    companion object {
        private const val TAG = "KaraokeAudioManager"
        private const val SAMPLE_RATE = 44100
        private const val CHANNEL_COUNT = 1
        private const val BITS_PER_SAMPLE = 16
    }
    
    fun playInstrumental(url: String, headers: Map<String, String> = emptyMap()) {
        Log.d(TAG, "Playing instrumental: $url")
        instrumentalPlayer?.release()
        instrumentalPausedPositionMs = 0
        instrumentalPrepared = false
        instrumentalPlayer = MediaPlayer().apply {
            setDataSource(context, Uri.parse(url), headers)
            setOnPreparedListener {
                instrumentalPrepared = true
                if (playWhenPrepared) {
                    seekTo(instrumentalPausedPositionMs)
                    start()
                }
            }
            setOnCompletionListener {
                if (!completionNotified) {
                    completionNotified = true
                    playWhenPrepared = false
                    onPlaybackComplete?.invoke()
                }
            }
            prepareAsync()
        }
    }
    
    fun playVocal(url: String, headers: Map<String, String> = emptyMap()) {
        Log.d(TAG, "Playing vocal: $url")
        vocalPlayer?.release()
        vocalPausedPositionMs = 0
        vocalPrepared = false
        vocalPlayer = MediaPlayer().apply {
            setDataSource(context, Uri.parse(url), headers)
            setOnPreparedListener {
                vocalPrepared = true
                if (playWhenPrepared) {
                    seekTo(vocalPausedPositionMs)
                    start()
                }
            }
            prepareAsync()
        }
        completionNotified = false
    }
    
    fun setInstrumentalVolume(volume: Float) {
        instrumentalPlayer?.setVolume(volume, volume)
    }
    
    fun setVocalVolume(volume: Float) {
        vocalPlayer?.setVolume(volume, volume)
    }
    
    fun stop() {
        Log.d(TAG, "Stopping playback")
        try {
            instrumentalPlayer?.let {
                if (it.isPlaying) it.stop()
                it.release()
            }
            vocalPlayer?.let {
                if (it.isPlaying) it.stop()
                it.release()
            }
        } catch (e: Exception) {
            Log.e(TAG, "Error stopping players", e)
        }
        instrumentalPlayer = null
        vocalPlayer = null
        instrumentalPausedPositionMs = 0
        vocalPausedPositionMs = 0
        instrumentalPrepared = false
        vocalPrepared = false
        playWhenPrepared = false
    }

    fun pausePlayback() {
        playWhenPrepared = false
        try {
            instrumentalPlayer?.let {
                if (it.isPlaying) {
                    instrumentalPausedPositionMs = it.currentPosition
                    it.pause()
                }
            }
            vocalPlayer?.let {
                if (it.isPlaying) {
                    vocalPausedPositionMs = it.currentPosition
                    it.pause()
                }
            }
            Log.d(TAG, "Playback paused at i=$instrumentalPausedPositionMs, v=$vocalPausedPositionMs")
        } catch (e: Exception) {
            Log.e(TAG, "Error pausing playback", e)
        }
    }

    fun resumePlayback() {
        playWhenPrepared = true
        completionNotified = false
        try {
            instrumentalPlayer?.let {
                if (instrumentalPrepared && !it.isPlaying) {
                    it.seekTo(instrumentalPausedPositionMs)
                    it.start()
                }
            }
            vocalPlayer?.let {
                if (vocalPrepared && !it.isPlaying) {
                    it.seekTo(vocalPausedPositionMs)
                    it.start()
                }
            }
            Log.d(TAG, "Playback resumed from i=$instrumentalPausedPositionMs, v=$vocalPausedPositionMs")
        } catch (e: Exception) {
            Log.e(TAG, "Error resuming playback", e)
        }
    }

    fun rewindToStart() {
        try {
            instrumentalPausedPositionMs = 0
            vocalPausedPositionMs = 0
            instrumentalPlayer?.seekTo(0)
            vocalPlayer?.seekTo(0)
            completionNotified = false
            Log.d(TAG, "Playback rewound to start")
        } catch (e: Exception) {
            Log.e(TAG, "Error rewinding playback", e)
        }
    }
    
    fun startRecording(outputFile: File): Boolean {
        Log.d(TAG, "Starting recording to: ${outputFile.absolutePath}")
        if (isRecording.get()) {
            Log.w(TAG, "Already recording")
            return false
        }
        
        return try {
            if (ActivityCompat.checkSelfPermission(
                    context,
                    Manifest.permission.RECORD_AUDIO
                ) != PackageManager.PERMISSION_GRANTED
            ) {
                Log.e(TAG, "Record permission not granted")
                return false
            }
            
            val minBufferSize = AudioRecord.getMinBufferSize(
                SAMPLE_RATE,
                AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT
            )
            
            audioRecord = AudioRecord(
                MediaRecorder.AudioSource.MIC,
                SAMPLE_RATE,
                AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT,
                minBufferSize * 2
            )
            
            if (audioRecord?.state != AudioRecord.STATE_INITIALIZED) {
                Log.e(TAG, "AudioRecord initialization failed")
                return false
            }
            
            audioRecord?.startRecording()
            isRecording.set(true)
            
            recordingThread = Thread {
                writeAudioToFile(outputFile)
            }.apply { 
                name = "AudioRecordingThread"
                start() 
            }
            
            Log.d(TAG, "Recording started successfully")
            true
        } catch (e: Exception) {
            Log.e(TAG, "Exception in startRecording", e)
            false
        }
    }
    
    fun stopRecording() {
        Log.d(TAG, "Stopping recording")
        isRecording.set(false)
        recordingThread?.join(1000)
        
        try {
            audioRecord?.let {
                if (it.recordingState == AudioRecord.RECORDSTATE_RECORDING) {
                    it.stop()
                }
                it.release()
            }
        } catch (e: Exception) {
            Log.e(TAG, "Error stopping AudioRecord", e)
        }
        audioRecord = null
        recordingThread = null
    }
    
    private fun writeAudioToFile(file: File) {
        val buffer = ShortArray(1024)
        val outputStream = FileOutputStream(file)
        var totalBytes = 0L
        
        try {
            // Reserve WAV header first, then patch it with final sizes.
            outputStream.write(ByteArray(44))
            while (isRecording.get()) {
                val read = audioRecord?.read(buffer, 0, buffer.size) ?: 0
                if (read > 0) {
                    val byteBuffer = ByteArray(read * 2)
                    for (i in 0 until read) {
                        byteBuffer[i * 2] = (buffer[i].toInt() and 0x00FF).toByte()
                        byteBuffer[i * 2 + 1] = (buffer[i].toInt() shr 8).toByte()
                    }
                    outputStream.write(byteBuffer)
                    totalBytes += byteBuffer.size
                }
            }
            Log.d(TAG, "Finished writing to file. Total bytes: $totalBytes")
        } catch (e: Exception) {
            Log.e(TAG, "Error writing audio to file", e)
        } finally {
            outputStream.flush()
            outputStream.close()
            try {
                writeWavHeader(file, totalBytes)
            } catch (e: Exception) {
                Log.e(TAG, "Failed to finalize WAV header", e)
            }
        }
    }

    private fun writeWavHeader(file: File, dataSize: Long) {
        val byteRate = SAMPLE_RATE * CHANNEL_COUNT * BITS_PER_SAMPLE / 8
        val blockAlign = CHANNEL_COUNT * BITS_PER_SAMPLE / 8
        val totalDataLen = dataSize + 36

        RandomAccessFile(file, "rw").use { raf ->
            raf.seek(0)
            raf.writeBytes("RIFF")
            raf.write(intToLittleEndian(totalDataLen.toInt()))
            raf.writeBytes("WAVE")
            raf.writeBytes("fmt ")
            raf.write(intToLittleEndian(16)) // PCM chunk size
            raf.write(shortToLittleEndian(1)) // PCM format
            raf.write(shortToLittleEndian(CHANNEL_COUNT.toShort()))
            raf.write(intToLittleEndian(SAMPLE_RATE))
            raf.write(intToLittleEndian(byteRate))
            raf.write(shortToLittleEndian(blockAlign.toShort()))
            raf.write(shortToLittleEndian(BITS_PER_SAMPLE.toShort()))
            raf.writeBytes("data")
            raf.write(intToLittleEndian(dataSize.toInt()))
        }
    }

    private fun intToLittleEndian(value: Int): ByteArray {
        return byteArrayOf(
            (value and 0xFF).toByte(),
            (value shr 8 and 0xFF).toByte(),
            (value shr 16 and 0xFF).toByte(),
            (value shr 24 and 0xFF).toByte()
        )
    }

    private fun shortToLittleEndian(value: Short): ByteArray {
        return byteArrayOf(
            (value.toInt() and 0xFF).toByte(),
            (value.toInt() shr 8 and 0xFF).toByte()
        )
    }
}
