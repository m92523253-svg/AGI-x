package com.agixresearch.agixat

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.rule.ActivityTestRule
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import androidx.test.espresso.Espresso.onView
import androidx.test.espresso.matcher.ViewMatchers.withText\nimport androidx.test.espresso.matcher.ViewMatchers.isDisplayed
import androidx.test.espresso.assertion.ViewAssertions.matches

@RunWith(AndroidJUnit4::class)
class LaunchTest {
    @get:Rule val activity = ActivityTestRule(MainActivity::class.java)
    @Test fun launchesResearchAssistant() {
        onView(withText("AGI-XAT Research")).check(matches(isDisplayed()))
    }
}
