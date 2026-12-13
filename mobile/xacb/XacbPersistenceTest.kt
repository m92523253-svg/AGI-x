package com.xat.mobile

import android.content.Intent
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.uiautomator.UiDevice
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class XacbPersistenceTest {
    @Test
    fun approvedWriteAndAuditSurviveForceStopAndRelaunch() {
        val instrumentation = InstrumentationRegistry.getInstrumentation()
        val context = instrumentation.targetContext
        instrumentation.startActivitySync(Intent(context, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        UiDevice.getInstance(instrumentation).waitForIdle()

        val database = context.openOrCreateDatabase("xat-research-vault.db", 0, null)
        database.rawQuery("SELECT COUNT(*) FROM entries WHERE title=? AND verified=0",
            arrayOf("XACB_CI_PERSISTENCE_SENTINEL")).use {
            assertTrue(it.moveToFirst())
            assertEquals("Approved memory did not survive app process restart", 1, it.getInt(0))
        }
        database.rawQuery("SELECT status FROM xacb_audit WHERE request_id=?",
            arrayOf("f4e4c53e-7c65-4b65-9a12-001122334455")).use {
            assertTrue("Approved write audit row missing after restart", it.moveToFirst())
            assertEquals("completed", it.getString(0))
        }
        database.rawQuery("SELECT status FROM xacb_audit WHERE request_id=?",
            arrayOf("c5d6e7f8-2222-4222-8222-222222222222")).use {
            assertTrue("Rejected write audit row missing after restart", it.moveToFirst())
            assertEquals("rejected", it.getString(0))
        }
        database.close()
    }
}
