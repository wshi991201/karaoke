package com.karaoke.network

import okhttp3.OkHttpClient
import okhttp3.Request
import com.google.gson.Gson
import com.google.gson.JsonObject
import okhttp3.MultipartBody
import okhttp3.RequestBody.Companion.toRequestBody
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

data class AuthUser(
    val id: String,
    val username: String
)

data class AuthResponse(
    val message: String? = null,
    val token: String? = null,
    val user: AuthUser? = null,
    val error: String? = null
)

data class HistoryEntry(
    val id: String,
    val user_id: String,
    val song_id: String,
    val song_title: String,
    val analysis_result: JsonObject? = null,
    val recorded_at: String
)

class ApiClient(private val baseUrl: String = "http://192.168.1.102:5001/api") {
    private val client = OkHttpClient.Builder()
        .connectTimeout(15, TimeUnit.SECONDS)
        .readTimeout(120, TimeUnit.SECONDS)
        .writeTimeout(120, TimeUnit.SECONDS)
        .callTimeout(180, TimeUnit.SECONDS)
        .build()
    private val gson = Gson()
    private var activeBaseUrl: String = baseUrl
    private var authToken: String? = null
    private val fallbackBaseUrls = listOf(
        "http://192.168.1.102:5001/api", // Physical device on same LAN
        "http://127.0.0.1:5001/api",     // adb reverse tcp:5001 tcp:5001
        "http://10.0.2.2:5001/api",     // Android emulator -> host machine
        "http://localhost:5001/api"      // emulator/adb reverse alias
    )
    
    private fun candidateBaseUrls(): List<String> {
        return (listOf(activeBaseUrl) + fallbackBaseUrls).distinct()
    }

    fun setAuthToken(token: String?) {
        authToken = token
    }

    fun authHeaders(): Map<String, String> {
        val token = authToken ?: return emptyMap()
        return mapOf("Authorization" to "Bearer $token")
    }

    private fun withAuth(requestBuilder: Request.Builder): Request.Builder {
        val token = authToken
        if (!token.isNullOrBlank()) {
            requestBuilder.header("Authorization", "Bearer $token")
        }
        return requestBuilder
    }

    fun signup(username: String, pin: String): AuthResponse? {
        return authCall("/auth/signup", username, pin)
    }

    fun login(username: String, pin: String): AuthResponse? {
        return authCall("/auth/login", username, pin)
    }

    private fun authCall(path: String, username: String, pin: String): AuthResponse? {
        return try {
            val bodyJson = gson.toJson(mapOf("username" to username, "pin" to pin))
            val request = Request.Builder()
                .url("$activeBaseUrl$path")
                .post(bodyJson.toRequestBody("application/json".toMediaType()))
            val response = withAuth(request).build().let { client.newCall(it).execute() }
            val body = response.body?.string().orEmpty()
            if (body.isBlank()) {
                AuthResponse(error = "Empty auth response")
            } else {
                gson.fromJson(body, AuthResponse::class.java)
            }
        } catch (e: Exception) {
            AuthResponse(error = e.message ?: "Authentication request failed")
        }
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
                val response = client.newCall(withAuth(request).build()).execute()
                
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
            val response = client.newCall(withAuth(request).build()).execute()
            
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
            val response = client.newCall(withAuth(request).build()).execute()
            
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

    fun saveHistory(songId: String, analysis: VoiceAnalysisResult): Boolean {
        return try {
            val payload = mapOf(
                "song_id" to songId,
                "analysis_result" to mapOf(
                    "voice_type" to analysis.voice_type,
                    "confidence" to analysis.confidence,
                    "highest_note" to analysis.highest_note,
                    "lowest_note" to analysis.lowest_note,
                    "highest_frequency" to analysis.highest_frequency,
                    "lowest_frequency" to analysis.lowest_frequency,
                    "pitch_range" to analysis.pitch_range
                )
            )
            val request = Request.Builder()
                .url("$activeBaseUrl/history")
                .post(gson.toJson(payload).toRequestBody("application/json".toMediaType()))
            val response = client.newCall(withAuth(request).build()).execute()
            response.isSuccessful
        } catch (_: Exception) {
            false
        }
    }

    fun getHistory(): List<HistoryEntry>? {
        return try {
            val request = Request.Builder().url("$activeBaseUrl/history")
            val response = client.newCall(withAuth(request).build()).execute()
            if (!response.isSuccessful) {
                null
            } else {
                val body = response.body?.string() ?: return null
                gson.fromJson(body, Array<HistoryEntry>::class.java).toList()
            }
        } catch (_: Exception) {
            null
        }
    }
}
