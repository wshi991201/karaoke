package com.karaoke

import android.content.Intent
import android.os.Bundle
import android.widget.Button
import android.widget.EditText
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import com.karaoke.network.ApiClient
import com.karaoke.network.AuthSession

class LoginActivity : AppCompatActivity() {
    private lateinit var apiClient: ApiClient
    private lateinit var usernameInput: EditText
    private lateinit var pinInput: EditText
    private lateinit var statusView: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_login)

        val token = AuthSession.token(this)
        if (!token.isNullOrBlank()) {
            startMain()
            return
        }

        apiClient = ApiClient()
        usernameInput = findViewById(R.id.usernameInput)
        pinInput = findViewById(R.id.pinInput)
        statusView = findViewById(R.id.statusView)

        findViewById<Button>(R.id.signupButton).setOnClickListener { signup() }
        findViewById<Button>(R.id.loginButton).setOnClickListener { login() }
    }

    private fun signup() {
        authRequest(isSignup = true)
    }

    private fun login() {
        authRequest(isSignup = false)
    }

    private fun authRequest(isSignup: Boolean) {
        val username = usernameInput.text.toString().trim()
        val pin = pinInput.text.toString().trim()
        if (username.isEmpty() || pin.isEmpty()) {
            statusView.text = "Username and PIN are required."
            return
        }

        statusView.text = if (isSignup) "Creating account..." else "Logging in..."
        Thread {
            val response = if (isSignup) apiClient.signup(username, pin) else apiClient.login(username, pin)
            runOnUiThread {
                if (response?.token.isNullOrBlank() || response?.user == null) {
                    statusView.text = response?.error ?: "Authentication failed."
                    return@runOnUiThread
                }
                AuthSession.save(this, response.token!!, response.user.username)
                Toast.makeText(this, "Welcome ${response.user.username}", Toast.LENGTH_SHORT).show()
                startMain()
            }
        }.start()
    }

    private fun startMain() {
        startActivity(Intent(this, MainActivity::class.java))
        finish()
    }
}
