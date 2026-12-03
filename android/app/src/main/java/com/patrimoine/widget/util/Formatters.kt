package com.patrimoine.widget.util

import java.text.NumberFormat
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter
import java.util.Locale

object Formatters {
    private val frLocale = Locale.FRANCE
    private val eurFormat: NumberFormat
        get() = NumberFormat.getCurrencyInstance(frLocale).apply {
            maximumFractionDigits = 2
            minimumFractionDigits = 2
        }

    private val timeFormatter = DateTimeFormatter.ofPattern("dd/MM HH:mm", frLocale)
        .withZone(ZoneId.systemDefault())

    fun eur(amount: Double): String = eurFormat.format(amount)

    fun signedEur(amount: Double): String {
        val prefix = if (amount > 0) "+" else ""
        return "$prefix${eur(amount)}"
    }

    fun signedPct(pct: Double): String {
        val prefix = if (pct > 0) "+" else ""
        return String.format(frLocale, "%s%.2f %%", prefix, pct)
    }

    fun updatedAt(isoTimestamp: String): String =
        runCatching { timeFormatter.format(Instant.parse(isoTimestamp)) }
            .getOrDefault(isoTimestamp)
}
