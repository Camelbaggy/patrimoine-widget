package com.patrimoine.widget.data

import com.google.gson.annotations.SerializedName

data class AssetSummary(
    @SerializedName("value")
    val value: Double,
    @SerializedName("pnl_eur")
    val pnlEur: Double,
    @SerializedName("pnl_pct")
    val pnlPct: Double,
)

data class PortfolioData(
    @SerializedName("total_eur")
    val totalEur: Double,
    @SerializedName("daily_change_pct")
    val dailyChangePct: Double,
    @SerializedName("pea")
    val pea: AssetSummary,
    @SerializedName("crypto")
    val crypto: AssetSummary,
    @SerializedName("updated_at")
    val updatedAt: String,
)
