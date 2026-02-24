package com.karaoke

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Bundle
import android.widget.Button
import android.widget.SeekBar
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import com.karaoke.audio.AudioManager as KaraokeAudioManager
import com.karaoke.network.ApiClient
import com.karaoke.network.AuthSession
import java.io.File

class SingingActivity : AppCompatActivity() {
    private lateinit var apiClient: ApiClient
    private lateinit var audioManager: KaraokeAudioManager
    
    private lateinit var songTitle: TextView
    private lateinit var startButton: Button
    private lateinit var pauseResumeButton: Button
    private lateinit var stopButton: Button
    private lateinit var rewindButton: Button
    private lateinit var balanceSlider: SeekBar
    private lateinit var resultView: TextView
    
    private var songId: String? = null
    private var isRecording = false
    private var isPaused = false
    private var isAnalyzing = false
    private var recordingFile: File? = null
    
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_singing)

        val token = AuthSession.token(this)
        if (token.isNullOrBlank()) {
            startActivity(Intent(this, LoginActivity::class.java))
            finish()
            return
        }

        apiClient = ApiClient()
        apiClient.setAuthToken(token)
        audioManager = KaraokeAudioManager(this)
        audioManager.onPlaybackComplete = { runOnUiThread { onSongCompleted() } }
        
        songTitle = findViewById(R.id.songTitle)
        startButton = findViewById(R.id.startButton)
        pauseResumeButton = findViewById(R.id.pauseResumeButton)
        stopButton = findViewById(R.id.stopButton)
        rewindButton = findViewById(R.id.rewindButton)
        balanceSlider = findViewById(R.id.balanceSlider)
        resultView = findViewById(R.id.resultView)
        
        songId = intent.getStringExtra("songId") ?: return
        
        // Request permissions
        if (ContextCompat.checkSelfPermission(
                this,
                Manifest.permission.RECORD_AUDIO
            ) != PackageManager.PERMISSION_GRANTED
        ) {
            ActivityCompat.requestPermissions(
                this,
                arrayOf(Manifest.permission.RECORD_AUDIO),
                RECORD_PERMISSION_CODE
            )
        }
        
        loadSong()
        setupUI()
    }
    
    private fun loadSong() {
        Thread {
            val song = apiClient.getSong(songId ?: return@Thread)
            if (song != null) {
                runOnUiThread {
                    songTitle.text = "${song.title} - ${song.artist}"
                    val authHeaders = apiClient.authHeaders()
                    // Load tracks but do not autoplay; Start Singing controls playback.
                    audioManager.playInstrumental(apiClient.getInstrumentalUrl(song.id), authHeaders)
                    audioManager.playVocal(apiClient.getVocalUrl(song.id), authHeaders)
                }
            }
        }.start()
    }
    
    private fun setupUI() {
        startButton.setOnClickListener { startSinging() }
        pauseResumeButton.setOnClickListener { togglePauseResume() }
        stopButton.setOnClickListener { stopSinging() }
        rewindButton.setOnClickListener {
            if (isRecording) {
                resultView.text = "Pause first before rewinding."
                return@setOnClickListener
            }
            audioManager.rewindToStart()
            resultView.text = "Rewound to beginning"
        }
        
        balanceSlider.setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
            override fun onProgressChanged(seekBar: SeekBar?, progress: Int, fromUser: Boolean) {
                // progress: 0-100
                // 0 = all instrumental, 100 = all vocal
                val instrumentalVol = (100 - progress) / 100f
                val vocalVol = progress / 100f
                
                audioManager.setInstrumentalVolume(instrumentalVol)
                audioManager.setVocalVolume(vocalVol)
            }
            
            override fun onStartTrackingTouch(seekBar: SeekBar?) {}
            override fun onStopTrackingTouch(seekBar: SeekBar?) {}
        })
        
        balanceSlider.progress = 50 // Default: 50/50 mix
        pauseResumeButton.isEnabled = false
        stopButton.isEnabled = false
    }
    
    private fun startSinging() {
        if (isRecording) return
        if (isAnalyzing) return
        audioManager.resumePlayback()

        // Ensure each take starts with a fresh file and cannot reuse prior audio.
        recordingFile?.let {
            if (it.exists()) {
                it.delete()
            }
        }
        recordingFile = File(cacheDir, "vocal_recording_${System.currentTimeMillis()}.wav")
        val started = audioManager.startRecording(recordingFile!!)
        if (!started) {
            resultView.text = "Recording failed to start. Check microphone permission."
            return
        }
        
        isRecording = true
        isPaused = false
        startButton.isEnabled = false
        pauseResumeButton.isEnabled = true
        pauseResumeButton.text = "Pause"
        stopButton.isEnabled = true
        
        resultView.text = "Recording... 🎤"
    }
    
    private fun stopSinging() {
        if (!isRecording || isAnalyzing) return
        isRecording = false
        audioManager.stopRecording()
        audioManager.pausePlayback()
        isPaused = false
        
        startButton.isEnabled = true
        pauseResumeButton.isEnabled = false
        pauseResumeButton.text = "Pause"
        stopButton.isEnabled = false
        
        analyzeCurrentRecording()
    }

    private fun togglePauseResume() {
        if (!isRecording || isAnalyzing) return
        if (isPaused) {
            audioManager.resumePlayback()
            isPaused = false
            pauseResumeButton.text = "Pause"
            resultView.text = "Resumed playback"
        } else {
            audioManager.pausePlayback()
            isPaused = true
            pauseResumeButton.text = "Resume"
            resultView.text = "Paused playback"
        }
    }

    private fun onSongCompleted() {
        if (isAnalyzing) return
        audioManager.pausePlayback()
        if (isRecording) {
            isRecording = false
            audioManager.stopRecording()
            startButton.isEnabled = true
            stopButton.isEnabled = false
            pauseResumeButton.isEnabled = false
            pauseResumeButton.text = "Pause"
            resultView.text = "Song ended. Analyzing voice..."
            analyzeCurrentRecording()
        } else {
            resultView.text = "Song ended."
        }
    }

    private fun analyzeCurrentRecording() {
        isAnalyzing = true
        resultView.text = "Analyzing voice..."

        val fileToAnalyze = recordingFile
        if (fileToAnalyze != null && fileToAnalyze.exists() && fileToAnalyze.length() > 44) {
            // Analyze voice
            Thread {
                val analysis = apiClient.analyzeVoice(fileToAnalyze)
                runOnUiThread {
                    if (analysis != null && analysis.status == "success") {
                        displayResults(analysis)
                        songId?.let { resolvedSongId ->
                            Thread {
                                val saved = apiClient.saveHistory(resolvedSongId, analysis)
                                runOnUiThread {
                                    if (!saved) {
                                        resultView.append("\n\n(History save failed)")
                                    }
                                }
                            }.start()
                        }
                    } else {
                        resultView.text = "Analysis failed: ${analysis?.error ?: analysis?.reason ?: "Unknown error"}"
                    }
                    // Make sure past take data is never reused for the next analyze.
                    fileToAnalyze.delete()
                    isAnalyzing = false
                }
            }.start()
        } else {
            resultView.text = "No valid recording found to analyze."
            isAnalyzing = false
        }
    }
    
    private fun displayResults(analysis: com.karaoke.network.VoiceAnalysisResult) {
        val result = """
            🎉 Performance Results
            
            Voice Type: ${analysis.voice_type?.uppercase()}
            Confidence: ${String.format("%.1f%%", (analysis.confidence ?: 0.0) * 100)}
            
            📊 Range:
            Lowest: ${analysis.lowest_note} (${String.format("%.0f", analysis.lowest_frequency ?: 0.0)} Hz)
            Highest: ${analysis.highest_note} (${String.format("%.0f", analysis.highest_frequency ?: 0.0)} Hz)
            Range Span: ${String.format("%.0f", analysis.pitch_range ?: 0.0)} Hz
        """.trimIndent()
        
        resultView.text = result
    }
    
    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<String>,
        grantResults: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == RECORD_PERMISSION_CODE && grantResults.isNotEmpty()
            && grantResults[0] == PackageManager.PERMISSION_GRANTED
        ) {
            // Permission granted
        }
    }

    override fun onDestroy() {
        super.onDestroy()
        audioManager.stop()
        audioManager.stopRecording()
    }
    
    companion object {
        private const val RECORD_PERMISSION_CODE = 100
    }
}
