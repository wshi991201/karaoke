package com.karaoke

import android.os.Bundle
import android.text.Editable
import android.text.TextWatcher
import android.widget.EditText
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.recyclerview.widget.RecyclerView
import androidx.recyclerview.widget.LinearLayoutManager
import com.karaoke.network.ApiClient
import com.karaoke.network.SongInfo
import com.karaoke.ui.SongAdapter

class MainActivity : AppCompatActivity() {
    private lateinit var apiClient: ApiClient
    private lateinit var songRecyclerView: RecyclerView
    private lateinit var searchInput: EditText
    private lateinit var songAdapter: SongAdapter
    private var allSongs: List<SongInfo> = emptyList()
    
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        
        apiClient = ApiClient()
        songRecyclerView = findViewById(R.id.songRecyclerView)
        searchInput = findViewById(R.id.searchInput)
        songRecyclerView.layoutManager = LinearLayoutManager(this)
        songAdapter = SongAdapter(emptyList(), this::onSongSelected)
        songRecyclerView.adapter = songAdapter
        
        searchInput.addTextChangedListener(object : TextWatcher {
            override fun beforeTextChanged(s: CharSequence?, start: Int, count: Int, after: Int) {}
            override fun onTextChanged(s: CharSequence?, start: Int, before: Int, count: Int) {}
            override fun afterTextChanged(s: Editable?) {
                applySearchFilter(s?.toString().orEmpty())
            }
        })
        
        loadSongs()
    }
    
    private fun loadSongs() {
        Thread {
            val songs = apiClient.getSongs()
            runOnUiThread {
                if (songs != null) {
                    allSongs = songs
                    applySearchFilter(searchInput.text?.toString().orEmpty())
                    if (songs.isEmpty()) {
                        Toast.makeText(this, "No songs found on backend", Toast.LENGTH_SHORT).show()
                    }
                } else {
                    Toast.makeText(
                        this,
                        "Failed to load songs. Ensure backend is reachable on port 5001.",
                        Toast.LENGTH_LONG
                    ).show()
                }
            }
        }.start()
    }

    private fun applySearchFilter(query: String) {
        val normalized = query.trim().lowercase()
        val filtered = if (normalized.isEmpty()) {
            allSongs
        } else {
            allSongs.filter {
                it.title.lowercase().contains(normalized) || it.artist.lowercase().contains(normalized)
            }
        }
        songAdapter.updateSongs(filtered)
    }
    
    private fun onSongSelected(songId: String) {
        val intent = android.content.Intent(this, SingingActivity::class.java)
        intent.putExtra("songId", songId)
        startActivity(intent)
    }
}
