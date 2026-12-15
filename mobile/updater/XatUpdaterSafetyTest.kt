package com.xat.mobile

import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class XatUpdaterSafetyTest {
    @Test
    fun versionsAreComparedNumericallyAndMalformedValuesAreRejected() {
        assertEquals(1, XatUpdater.compareVersions("0.5.10", "0.5.9"))
        assertEquals(-1, XatUpdater.compareVersions("0.5.1", "0.5.2"))
        assertEquals(0, XatUpdater.compareVersions("v0.5.1", "0.5.1"))
        assertEquals(0, XatUpdater.compareVersions("0.5.1-beta", "0.5.1"))
        expectRejected { XatUpdater.compareVersions("latest", "0.5.1") }
        expectRejected { XatUpdater.compareVersions("0..1", "0.5.1") }
    }

    @Test
    fun checksumSidecarMustContainAFullSha256Digest() {
        val digest = "a".repeat(64)
        assertEquals(digest, XatUpdater.parseSha256Sidecar("$digest  XAT-0.5.1-Android.apk"))
        expectRejected { XatUpdater.parseSha256Sidecar("not-a-checksum") }
        expectRejected { XatUpdater.parseSha256Sidecar("") }
        expectRejected { XatUpdater.parseSha256Sidecar("a".repeat(63)) }
    }

    @Test
    fun updaterAcceptsOnlyAbsoluteHttpsUrls() {
        assertEquals("https://github.com/releases/latest", XatUpdater.requireHttpsUrl("https://github.com/releases/latest"))
        expectRejected { XatUpdater.requireHttpsUrl("http://github.com/releases/latest") }
        expectRejected { XatUpdater.requireHttpsUrl("https:///missing-host") }
        expectRejected { XatUpdater.requireHttpsUrl("javascript:alert(1)") }
    }

    private fun expectRejected(block: () -> Unit) {
        try {
            block()
            fail("Expected input to be rejected")
        } catch (_: IllegalArgumentException) {
            assertTrue(true)
        }
    }
}
