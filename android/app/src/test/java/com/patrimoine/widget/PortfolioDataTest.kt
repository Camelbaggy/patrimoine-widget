package com.patrimoine.widget

import com.google.gson.Gson
import com.patrimoine.widget.data.PortfolioData
import org.junit.Assert.assertEquals
import org.junit.Test

class PortfolioDataTest {

    @Test
    fun `parses backend json contract accurately`() {
        val json = """
            {
              "total_eur": 45250.75,
              "daily_change_pct": 1.24,
              "pea": {
                "value": 30000.50,
                "pnl_eur": 4500.25,
                "pnl_pct": 17.65
              },
              "crypto": {
                "value": 15250.25,
                "pnl_eur": -320.10,
                "pnl_pct": -2.06
              },
              "updated_at": "2026-12-02T19:00:00Z"
            }
        """.trimIndent()

        val data = Gson().fromJson(json, PortfolioData::class.java)

        assertEquals(45250.75, data.totalEur, 0.001)
        assertEquals(1.24, data.dailyChangePct, 0.001)
        assertEquals(30000.50, data.pea.value, 0.001)
        assertEquals(4500.25, data.pea.pnlEur, 0.001)
        assertEquals(17.65, data.pea.pnlPct, 0.001)
        assertEquals(15250.25, data.crypto.value, 0.001)
        assertEquals(-320.10, data.crypto.pnlEur, 0.001)
        assertEquals(-2.06, data.crypto.pnlPct, 0.001)
        assertEquals("2026-12-02T19:00:00Z", data.updatedAt)
    }
}
