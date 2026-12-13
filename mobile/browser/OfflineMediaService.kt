package com.xat.mobile

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.content.pm.ServiceInfo
import android.media.AudioAttributes
import android.media.MediaPlayer
import android.media.session.MediaSession
import android.media.session.PlaybackState
import android.net.Uri
import android.os.Build
import android.os.IBinder

class OfflineMediaService : Service() {
    private var player: MediaPlayer? = null
    private lateinit var session: MediaSession
    private var currentTitle = "Offline media"
    private var currentUri: String? = null

    override fun onCreate() {
        super.onCreate()
        createChannel()
        session = MediaSession(this, "XATOfflineMedia").apply {
            setCallback(object : MediaSession.Callback() {
                override fun onPlay() { resumePlayback() }
                override fun onPause() { pausePlayback() }
                override fun onStop() { stopPlayback(true) }
            })
            isActive = true
        }
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_PLAY -> {
                currentUri = intent.getStringExtra(EXTRA_URI)
                currentTitle = intent.getStringExtra(EXTRA_TITLE) ?: "Offline media"
                if (currentUri.isNullOrBlank()) {
                    stopSelf()
                    return START_NOT_STICKY
                }
                startForegroundCompat(buildNotification("Preparing media", false))
                preparePlayback(currentUri!!)
            }
            ACTION_TOGGLE -> {
                if (player?.isPlaying == true) pausePlayback() else resumePlayback()
            }
            ACTION_STOP -> stopPlayback(true)
        }
        return START_NOT_STICKY
    }

    private fun preparePlayback(rawUri: String) {
        player?.release()
        player = null
        try {
            val media = MediaPlayer()
            player = media
            media.setAudioAttributes(
                AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                    .build()
            )
            media.setWakeMode(applicationContext, android.os.PowerManager.PARTIAL_WAKE_LOCK)
            media.setOnPreparedListener {
                it.start()
                publishState(PlaybackState.STATE_PLAYING)
                updateNotification()
            }
            media.setOnCompletionListener {
                publishState(PlaybackState.STATE_STOPPED)
                stopForeground(true)
                stopSelf()
            }
            media.setOnErrorListener { _, _, _ ->
                stopPlayback(true)
                true
            }
            media.setDataSource(this, Uri.parse(rawUri))
            media.prepareAsync()
            publishState(PlaybackState.STATE_BUFFERING)
        } catch (_: Exception) {
            stopPlayback(true)
        }
    }

    private fun resumePlayback() {
        val media = player
        if (media == null) {
            val uri = currentUri ?: return
            preparePlayback(uri)
            return
        }
        try {
            if (!media.isPlaying) media.start()
            publishState(PlaybackState.STATE_PLAYING)
            updateNotification()
        } catch (_: Exception) {
            stopPlayback(true)
        }
    }

    private fun pausePlayback() {
        try {
            player?.takeIf { it.isPlaying }?.pause()
            publishState(PlaybackState.STATE_PAUSED)
            updateNotification()
        } catch (_: Exception) {
            stopPlayback(true)
        }
    }

    private fun stopPlayback(stopService: Boolean) {
        runCatching { player?.stop() }
        player?.release()
        player = null
        publishState(PlaybackState.STATE_STOPPED)
        stopForeground(true)
        if (stopService) stopSelf()
    }

    private fun publishState(state: Int) {
        val media = player
        val position = runCatching { media?.currentPosition?.toLong() ?: 0L }.getOrDefault(0L)
        val actions = PlaybackState.ACTION_PLAY or PlaybackState.ACTION_PAUSE or
            PlaybackState.ACTION_PLAY_PAUSE or PlaybackState.ACTION_STOP
        session.setPlaybackState(
            PlaybackState.Builder()
                .setActions(actions)
                .setState(state, position, if (state == PlaybackState.STATE_PLAYING) 1f else 0f)
                .build()
        )
        session.setMetadata(
            android.media.MediaMetadata.Builder()
                .putString(android.media.MediaMetadata.METADATA_KEY_TITLE, currentTitle)
                .putLong(android.media.MediaMetadata.METADATA_KEY_DURATION,
                    runCatching { media?.duration?.toLong() ?: 0L }.getOrDefault(0L))
                .build()
        )
    }

    private fun updateNotification() {
        val playing = player?.isPlaying == true
        val notification = buildNotification(if (playing) "Playing offline" else "Paused", playing)
        val manager = getSystemService(NOTIFICATION_SERVICE) as NotificationManager
        manager.notify(NOTIFICATION_ID, notification)
    }

    private fun buildNotification(status: String, playing: Boolean): Notification {
        val toggle = PendingIntent.getService(
            this, 1, Intent(this, OfflineMediaService::class.java).setAction(ACTION_TOGGLE),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        val stop = PendingIntent.getService(
            this, 2, Intent(this, OfflineMediaService::class.java).setAction(ACTION_STOP),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        val playPauseIcon = if (playing) android.R.drawable.ic_media_pause else android.R.drawable.ic_media_play
        val playPauseText = if (playing) "Pause" else "Play"
        return Notification.Builder(this, CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_media_play)
            .setContentTitle(currentTitle)
            .setContentText("XAT · $status")
            .setVisibility(Notification.VISIBILITY_PUBLIC)
            .setOngoing(playing)
            .addAction(Notification.Action.Builder(playPauseIcon, playPauseText, toggle).build())
            .addAction(Notification.Action.Builder(android.R.drawable.ic_menu_close_clear_cancel, "Stop", stop).build())
            .setStyle(Notification.MediaStyle().setMediaSession(session.sessionToken).setShowActionsInCompactView(0, 1))
            .build()
    }

    private fun startForegroundCompat(notification: Notification) {
        if (Build.VERSION.SDK_INT >= 29) {
            startForeground(NOTIFICATION_ID, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK)
        } else {
            startForeground(NOTIFICATION_ID, notification)
        }
    }

    private fun createChannel() {
        if (Build.VERSION.SDK_INT >= 26) {
            val channel = NotificationChannel(CHANNEL_ID, "XAT media playback", NotificationManager.IMPORTANCE_LOW)
            (getSystemService(NOTIFICATION_SERVICE) as NotificationManager).createNotificationChannel(channel)
        }
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onDestroy() {
        runCatching { player?.release() }
        player = null
        if (::session.isInitialized) {
            session.isActive = false
            session.release()
        }
        super.onDestroy()
    }

    companion object {
        const val ACTION_PLAY = "com.xat.mobile.media.PLAY"
        const val ACTION_TOGGLE = "com.xat.mobile.media.TOGGLE"
        const val ACTION_STOP = "com.xat.mobile.media.STOP"
        const val EXTRA_URI = "media_uri"
        const val EXTRA_TITLE = "media_title"
        private const val CHANNEL_ID = "xat_media_playback"
        private const val NOTIFICATION_ID = 5206
    }
}
