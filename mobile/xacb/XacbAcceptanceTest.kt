package com.xat.mobile

import android.content.Context
import android.content.Intent
import android.database.sqlite.SQLiteDatabase
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.uiautomator.By
import androidx.test.uiautomator.UiDevice
import androidx.test.uiautomator.Until
import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import java.util.UUID
import java.util.regex.Pattern

@RunWith(AndroidJUnit4::class)
class XacbAcceptanceTest {
    private val instrumentation get() = InstrumentationRegistry.getInstrumentation()
    private val context get() = instrumentation.targetContext
    private val device get() = UiDevice.getInstance(instrumentation)

    private fun textIgnoreCase(value: String) =
        By.text(Pattern.compile("(?i)^" + Pattern.quote(value) + "$"))

    private fun launchMain() {
        instrumentation.startActivitySync(Intent(context, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        device.waitForIdle()
    }

    private fun openBridge() {
        if (!device.hasObject(By.desc("xacb_input"))) {
            if (!device.hasObject(By.text("Open XACB control bridge"))) launchMain()
            device.findObject(By.text("Open XACB control bridge")).click()
        }
        assertTrue("XACB input not rendered", device.wait(Until.hasObject(By.desc("xacb_input")), 10000))
    }

    private fun submit(json: String) {
        device.findObject(By.desc("xacb_input")).text = json
        device.findObject(By.desc("xacb_button_Process command")).click()
        device.waitForIdle()
    }

    private fun db(): SQLiteDatabase =
        SQLiteDatabase.openDatabase(context.getDatabasePath("xat-research-vault.db").path, null, SQLiteDatabase.OPEN_READWRITE)

    private fun entryCount(title: String): Int {
        db().use { database ->
            database.rawQuery("SELECT COUNT(*) FROM entries WHERE title=?", arrayOf(title)).use {
                assertTrue(it.moveToFirst()); return it.getInt(0)
            }
        }
    }

    private fun auditStatus(id: String): String? {
        db().use { database ->
            database.rawQuery("SELECT status FROM xacb_audit WHERE request_id=?", arrayOf(id)).use {
                return if (it.moveToFirst()) it.getString(0) else null
            }
        }
    }

    @Test
    fun incomingShareApprovalRejectionReplayAndChatGptHandoff() {
        launchMain()
        val incomingId = "a1b2c3d4-1111-4111-8111-111111111111"
        val incoming = JSONObject().put("protocol","xacb.v1").put("request_id",incomingId)
            .put("command","system.status").put("arguments",JSONObject()).toString()
        val share = Intent(context, MainActivity::class.java).apply {
            action = Intent.ACTION_SEND
            type = "text/plain"
            putExtra(Intent.EXTRA_TEXT, incoming)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP)
        }
        // Verify the real exported filter, then deliver the actual typed Intent through
        // Android's Activity launch path. Avoid shell-quoting JSON through am start,
        // which can alter or drop EXTRA_TEXT before MainActivity receives it.
        val resolved = device.executeShellCommand(
            "cmd package resolve-activity --brief -a android.intent.action.SEND -t text/plain -p com.xat.mobile"
        )
        assertTrue("Manifest does not resolve text/plain ACTION_SEND to XAT: $resolved",
            resolved.contains("com.xat.mobile") && resolved.contains("MainActivity"))
        // Use the normal Android app-launch path. startActivitySync waits for the
        // target Activity to become idle, but singleTop routes this second launch
        // through onNewIntent on the existing Activity; that path can time out even
        // when the app correctly receives and handles the share. Launch normally,
        // then assert the bridge UI appears as a result of the delivered Intent.
        context.startActivity(share)
        assertTrue("ACTION_SEND did not open the bridge", device.wait(Until.hasObject(By.desc("xacb_input")), 15000))
        device.waitForIdle()
        assertTrue("MainActivity did not route the incoming share into the private bridge",
            device.wait(Until.hasObject(By.desc("xacb_input")), 15000))
        val sharedInput = device.findObject(By.desc("xacb_input")).text
        assertTrue("Shared payload was not placed in the bridge input", sharedInput.contains(incomingId))
        assertNull("Shared text must not execute automatically", auditStatus(incomingId))

        device.findObject(By.desc("xacb_button_Process command")).click()
        assertTrue("Read-only command did not complete",
            device.wait(Until.hasObject(By.textContains("system.status")), 10000))
        assertEquals("completed", auditStatus(incomingId))

        openBridge()
        val title = "XACB_CI_PERSISTENCE_SENTINEL"
        val writeId = "f4e4c53e-7c65-4b65-9a12-001122334455"
        val write = JSONObject().put("protocol","xacb.v1").put("request_id",writeId)
            .put("command","memory.add").put("arguments",JSONObject()
                .put("title",title).put("body","CI acceptance record; deliberately unverified.").put("tags","ci,xacb")).toString()
        submit(write)
        val approvalDialogVisible = device.wait(Until.hasObject(By.text("Approve XAT write?")), 5000)
        val bridgeOutput = device.findObject(By.desc("xacb_output"))?.text ?: "<output view not visible>"
        assertTrue("Write approval dialog did not appear. Bridge output: " +
            bridgeOutput, approvalDialogVisible)
        device.findObject(textIgnoreCase("Approve")).click()
        assertTrue("Approved write result was not rendered",
            device.wait(Until.hasObject(By.textContains("\"saved\": true")), 5000))
        assertEquals(1, entryCount(title))
        assertEquals("completed", auditStatus(writeId))

        openBridge()
        submit(write)
        assertTrue("Duplicate request was not reported as replayed",
            device.wait(Until.hasObject(By.textContains("replayed")), 5000))
        assertEquals("Duplicate request created a second entry", 1, entryCount(title))

        val rejectTitle = "XACB_CI_REJECTION_SENTINEL"
        val rejectId = "c5d6e7f8-2222-4222-8222-222222222222"
        val reject = JSONObject().put("protocol","xacb.v1").put("request_id",rejectId)
            .put("command","research.note.add").put("arguments",JSONObject()
                .put("title",rejectTitle).put("body","This must not be saved.").put("tags","ci")).toString()
        submit(reject)
        assertTrue("Rejection dialog did not appear",
            device.wait(Until.hasObject(By.text("Approve XAT write?")), 5000))
        device.findObject(textIgnoreCase("Reject")).click()
        assertTrue("Rejected command result was not rendered",
            device.wait(Until.hasObject(By.textContains("approval_denied")), 5000))
        assertEquals(0, entryCount(rejectTitle))
        assertEquals("rejected", auditStatus(rejectId))

        openBridge()
        val chooserProbe = Intent.createChooser(
            Intent(Intent.ACTION_SEND).setType("text/plain"),
            null
        )
        val chooserPackage = chooserProbe.resolveActivity(context.packageManager)?.packageName
        assertNotNull("No Android ACTION_CHOOSER handler is installed", chooserPackage)
        assertNotEquals("Share handoff resolved back into XAT instead of the system chooser",
            context.packageName, chooserPackage)
        device.findObject(By.desc("xacb_button_Share result with ChatGPT")).click()
        assertTrue("Android Sharesheet did not open for the response handoff",
            device.wait(Until.hasObject(By.pkg(chooserPackage!!)), 10000))
        device.pressBack()
    }
}
