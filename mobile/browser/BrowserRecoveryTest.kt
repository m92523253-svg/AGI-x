package com.xat.mobile

import android.content.Intent
import android.webkit.WebView
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class BrowserRecoveryTest {
    @Test
    fun rendererLossClosesTabsIsIdempotentAndAllowsRestart() {
        val instrumentation = InstrumentationRegistry.getInstrumentation()
        val context = instrumentation.targetContext
        val activity = instrumentation.startActivitySync(
            Intent(context, BrowserActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        ) as BrowserActivity

        instrumentation.runOnMainSync {
            val tabsField = BrowserActivity::class.java.getDeclaredField("tabs").apply { isAccessible = true }
            @Suppress("UNCHECKED_CAST")
            val tabs = tabsField.get(activity) as MutableList<Pair<String, WebView>>
            assertEquals("Browser should create one initial tab", 1, tabs.size)
            val crashedWebView = tabs.first().second

            val recovery = BrowserActivity::class.java.getDeclaredMethod(
                "handleRendererCrash", WebView::class.java, Boolean::class.javaPrimitiveType!!
            ).apply { isAccessible = true }
            recovery.invoke(activity, crashedWebView, true)

            val recoveryField = BrowserActivity::class.java.getDeclaredField("rendererRecoveryInProgress").apply {
                isAccessible = true
            }
            assertTrue("Renderer recovery guard was not set", recoveryField.getBoolean(activity))
            assertTrue("Renderer loss must close all affected tabs", tabs.isEmpty())

            val frameField = BrowserActivity::class.java.getDeclaredField("frame").apply { isAccessible = true }
            val frame = frameField.get(activity) as android.widget.FrameLayout
            assertTrue("Recovery panel was not rendered", frame.childCount > 0)

            // A second callback from another WebView sharing the dead renderer
            // must not recursively tear down the recovery panel.
            recovery.invoke(activity, crashedWebView, true)
            assertTrue("Duplicate renderer callback recreated dead tabs", tabs.isEmpty())
            assertTrue("Duplicate callback removed the recovery panel", frame.childCount > 0)

            val newTab = BrowserActivity::class.java.getDeclaredMethod("newTab", String::class.java).apply {
                isAccessible = true
            }
            newTab.invoke(activity, "https://example.com")
            assertEquals("Browser did not recover into a fresh tab", 1, tabs.size)
            assertFalse("Fresh tab did not clear the recovery guard", recoveryField.getBoolean(activity))
            activity.finish()
        }
    }
}
