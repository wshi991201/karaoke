package com.karaoke.network

import okhttp3.OkHttpClient
import okhttp3.Request
import com.google.gson.Gson
import okhttp3.MultipartBody
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.RequestBody.Companion.asRequestBody
import java.io.File
import java.util.concurrent.TimeUnit

data class SongInfo(
    val id: String,
    val title: String,
    val artist: String,
    val duration: Double,
    val separated: Boolean
)

data class VoiceAnalysisResult(
    val status: String,
    val voice_type: String?,
    val confidence: Double?,
    val highest_note: String?,
    val lowest_note: String?,
    val highest_frequency: Double?,
    val lowest_frequency: Double?,
    val pitch_range: Double?,
    val error: String?,
    val reason: String? = null
)

class ApiClient(private val baseUrl: String = "http://10.0.2.2:5001/api") {
    private val client = OkHttpClient.Builder()
        .connectTimeout(15, TimeUnit.SECONDS)
        .readTimeout(120, TimeUnit.SECONDS)
        .writeTimeout(120, TimeUnit.SECONDS)
        .callTimeout(180, TimeUnit.SECONDS)
        .build()
    private val gson = Gson()
    private var activeBaseUrl: String = baseUrl
    private val fallbackBaseUrls = listOf(
        "http://10.0.2.2:5001/api",     // Android emulator -> host machine
        "http://192.168.1.102:5001/api" // Physical device on same LAN
    )
    
    private fun candidateBaseUrls(): List<String> {
        return (listOf(activeBaseUrl) + fallbackBaseUrls).distinct()
    }
    
    fun getSongs(query: String? = null): List<SongInfo>? {
        for (base in candidateBaseUrls()) {
            try {
                val songsUrl = if (query.isNullOrBlank()) {
                    "$base/songs"
                } else {
                    "$base/songs?q=${java.net.URLEncoder.encode(query, "UTF-8")}"
                }
                val request = Request.Builder()
                    .url(songsUrl)
                    .build()
                
                val response = client.newCall(request).execute()
                if (response.isSuccessful) {
                    val body = response.body?.string() ?: return null
                    activeBaseUrl = base
                    return gson.fromJson(body, Array<SongInfo>::class.java).toList()
                }
            } catch (e: Exception) {
                // Try next base URL candidate.
                e.printStackTrace()
            }
        }
        return null
    }
    
    fun getSong(songId: String): SongInfo? {
        return try {
            val request = Request.Builder()
                .url("$activeBaseUrl/songs/$songId")
                .build()
            
            val response = client.newCall(request).execute()
            if (response.isSuccessful) {
                val body = response.body?.string() ?: return null
                gson.fromJson(body, SongInfo::class.java)
            } else null
        } catch (e: Exception) {
            e.printStackTrace()
            null
        }
    }
    
    fun getInstrumentalUrl(songId: String): String {
        return "$activeBaseUrl/songs/$songId/instrumental"
    }
    
    fun getVocalUrl(songId: String): String {
        return "$activeBaseUrl/songs/$songId/vocal"
    }
    
    fun analyzeVoice(voiceFile: File): VoiceAnalysisResult? {
        return try {
            val requestBody = MultipartBody.Builder()
                .setType(MultipartBody.FORM)
                .addFormDataPart(
                    "file",
                    voiceFile.name,
                    voiceFile.asRequestBody("audio/wav".toMediaType())
                )
                .build()
            val request = Request.Builder()
                .url("$activeBaseUrl/voice/analyze")
                .post(requestBody)
                .build()
            
            val response = client.newCall(request).execute()
            val body = response.body?.string().orEmpty()
            if (!response.isSuccessful) {
                VoiceAnalysisResult(
                    status = "error",
                    voice_type = null,
                    confidence = null,
                    highest_note = null,
                    lowest_note = null,
                    highest_frequency = null,
                    lowest_frequency = null,
                    pitch_range = null,
                    error = "HTTP ${response.code}: ${body.take(300)}"
                )
            } else if (body.isBlank()) {
                VoiceAnalysisResult(
                    status = "error",
                    voice_type = null,
                    confidence = null,
                    highest_note = null,
                    lowest_note = null,
                    highest_frequency = null,
                    lowest_frequency = null,
                    pitch_range = null,
                    error = "Empty response body from backend"
                )
            } else {
                gson.fromJson(body, VoiceAnalysisResult::class.java)
            }
        } catch (e: Exception) {
            VoiceAnalysisResult(
                status = "error",
                voice_type = null,
                confidence = null,
                highest_note = null,
                lowest_note = null,
                highest_frequency = null,
                lowest_frequency = null,
                pitch_range = null,
                error = e.message ?: "Client exception during analyzeVoice"
            )
        }
    }
}
