package com.karaoke.ui

import android.view.LayoutInflater
import android.view.ViewGroup
import android.widget.TextView
import androidx.recyclerview.widget.RecyclerView
import com.karaoke.R
import com.karaoke.network.SongInfo

class SongAdapter(
    private var songs: List<SongInfo>,
    private val onSongClick: (String) -> Unit
) : RecyclerView.Adapter<SongAdapter.SongViewHolder>() {
    
    inner class SongViewHolder(val titleView: TextView) : RecyclerView.ViewHolder(titleView) {
        fun bind(song: SongInfo) {
            titleView.text = "${song.title} - ${song.artist}"
            titleView.setOnClickListener { onSongClick(song.id) }
        }
    }
    
    override fun onCreateViewHolder(parent: ViewGroup, viewType: Int): SongViewHolder {
        val textView = LayoutInflater.from(parent.context)
            .inflate(R.layout.item_song, parent, false) as TextView
        return SongViewHolder(textView)
    }
    
    override fun onBindViewHolder(holder: SongViewHolder, position: Int) {
        holder.bind(songs[position])
    }
    
    override fun getItemCount() = songs.size

    fun updateSongs(newSongs: List<SongInfo>) {
        songs = newSongs
        notifyDataSetChanged()
    }
}
