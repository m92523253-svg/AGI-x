package com.xat.mobile

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import android.database.sqlite.SQLiteDatabase
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class XacbPersistenceTest {
    @Test
    fun approvedWriteAndAuditSurviveForceStopAndRelaunch() {
        val instrumentation = InstrumentationRegistry.getInstrumentation()
        val context = instrumentation.targetContext
        // The workflow force-stops and relaunches MainActivity before this
        // test starts. Do not launch MainActivity again here: it is singleTop,
        // and startActivitySync would wait for a new Activity instead of the
        // existing Activity's singleTop delivery path.
        val database = SQLiteDatabase.openDatabase(
            context.getDatabasePath("xat-research-vault.db").path,
            null,
            SQLiteDatabase.OPEN_READONLY
        )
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
