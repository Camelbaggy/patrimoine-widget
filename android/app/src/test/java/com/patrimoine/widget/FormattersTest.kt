package com.patrimoine.widget

import com.patrimoine.widget.util.Formatters
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class FormattersTest {

    @Test
    fun `signedPct formats positive negative and zero percentages`() {
        assertEquals("+2,35 %", Formatters.signedPct(2.35))
        assertEquals("-1,50 %", Formatters.signedPct(-1.5))
        assertEquals("0,00 %", Formatters.signedPct(0.0))
    }

    @Test
    fun `signedEur prefixes positive values with plus`() {
        val positive = Formatters.signedEur(1250.5)
        assertTrue(positive.startsWith("+"))
        assertTrue(positive.contains("€"))

        val negative = Formatters.signedEur(-42.1)
        assertTrue(negative.startsWith("-"))
        assertTrue(negative.contains("€"))
    }

    @Test
    fun `updatedAt falls back to raw string on invalid timestamp`() {
        assertEquals("invalid-date", Formatters.updatedAt("invalid-date"))
    }
}
