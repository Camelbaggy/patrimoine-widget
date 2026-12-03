package com.patrimoine.widget.widget

import android.content.Context
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.glance.GlanceId
import androidx.glance.GlanceModifier
import androidx.glance.GlanceTheme
import androidx.glance.action.ActionParameters
import androidx.glance.action.actionStartActivity
import androidx.glance.action.clickable
import androidx.glance.appwidget.GlanceAppWidget
import androidx.glance.appwidget.action.ActionCallback
import androidx.glance.appwidget.action.actionRunCallback
import androidx.glance.appwidget.cornerRadius
import androidx.glance.appwidget.provideContent
import androidx.glance.background
import androidx.glance.layout.Alignment
import androidx.glance.layout.Column
import androidx.glance.layout.Row
import androidx.glance.layout.Spacer
import androidx.glance.layout.fillMaxSize
import androidx.glance.layout.fillMaxWidth
import androidx.glance.layout.height
import androidx.glance.layout.padding
import androidx.glance.layout.width
import androidx.glance.text.FontWeight
import androidx.glance.text.Text
import androidx.glance.text.TextStyle
import androidx.glance.unit.ColorProvider
import com.patrimoine.widget.MainActivity
import com.patrimoine.widget.data.AssetSummary
import com.patrimoine.widget.data.PortfolioData
import com.patrimoine.widget.data.PortfolioPreferences
import com.patrimoine.widget.util.Formatters
import com.patrimoine.widget.worker.PortfolioWorker

class PortfolioWidget : GlanceAppWidget() {

    override suspend fun provideGlance(context: Context, id: GlanceId) {
        val state = PortfolioPreferences(context).getState()

        provideContent {
            GlanceTheme {
                WidgetContent(
                    portfolio = state.portfolio,
                    lastError = state.lastError,
                )
            }
        }
    }
}

class RefreshPortfolioAction : ActionCallback {
    override suspend fun onAction(
        context: Context,
        glanceId: GlanceId,
        parameters: ActionParameters,
    ) {
        PortfolioWorker.enqueueImmediate(context, forceRefresh = true)
    }
}

@Composable
private fun WidgetContent(
    portfolio: PortfolioData?,
    lastError: String?,
) {
    val bgColor = ColorProvider(Color(0xFF12151C))
    val cardColor = ColorProvider(Color(0xFF1C212C))
    val primaryText = ColorProvider(Color(0xFFF3F5F8))
    val secondaryText = ColorProvider(Color(0xFF9AA4B2))
    val positiveColor = ColorProvider(Color(0xFF22C55E))
    val negativeColor = ColorProvider(Color(0xFFEF4444))
    val accentColor = ColorProvider(Color(0xFF38BDF8))

    Column(
        modifier = GlanceModifier
            .fillMaxSize()
            .background(bgColor)
            .cornerRadius(16.dp)
            .padding(12.dp)
            .clickable(actionStartActivity<MainActivity>()),
    ) {
        Row(
            modifier = GlanceModifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                text = "Patrimoine",
                style = TextStyle(
                    color = secondaryText,
                    fontSize = 12.sp,
                    fontWeight = FontWeight.Medium,
                ),
            )
            Spacer(modifier = GlanceModifier.defaultWeight())
            Text(
                text = "↻ Actualiser",
                modifier = GlanceModifier
                    .background(cardColor)
                    .cornerRadius(8.dp)
                    .padding(horizontal = 8.dp, vertical = 4.dp)
                    .clickable(actionRunCallback<RefreshPortfolioAction>()),
                style = TextStyle(
                    color = accentColor,
                    fontSize = 11.sp,
                    fontWeight = FontWeight.Bold,
                ),
            )
        }

        Spacer(modifier = GlanceModifier.height(6.dp))

        if (portfolio == null) {
            Text(
                text = lastError ?: "Touchez pour configurer l'API",
                style = TextStyle(color = primaryText, fontSize = 13.sp),
            )
        } else {
            val changeColor = if (portfolio.dailyChangePct >= 0.0) positiveColor else negativeColor

            Row(
                modifier = GlanceModifier.fillMaxWidth(),
                verticalAlignment = Alignment.Bottom,
            ) {
                Text(
                    text = Formatters.eur(portfolio.totalEur),
                    style = TextStyle(
                        color = primaryText,
                        fontSize = 20.sp,
                        fontWeight = FontWeight.Bold,
                    ),
                )
                Spacer(modifier = GlanceModifier.width(8.dp))
                Text(
                    text = Formatters.signedPct(portfolio.dailyChangePct),
                    style = TextStyle(
                        color = changeColor,
                        fontSize = 13.sp,
                        fontWeight = FontWeight.Bold,
                    ),
                )
            }

            Spacer(modifier = GlanceModifier.height(8.dp))

            AssetRow(
                label = "PEA",
                summary = portfolio.pea,
                cardColor = cardColor,
                primaryText = primaryText,
                secondaryText = secondaryText,
                positiveColor = positiveColor,
                negativeColor = negativeColor,
            )

            Spacer(modifier = GlanceModifier.height(6.dp))

            AssetRow(
                label = "Crypto",
                summary = portfolio.crypto,
                cardColor = cardColor,
                primaryText = primaryText,
                secondaryText = secondaryText,
                positiveColor = positiveColor,
                negativeColor = negativeColor,
            )

            Spacer(modifier = GlanceModifier.height(6.dp))

            Text(
                text = "MAJ : ${Formatters.updatedAt(portfolio.updatedAt)}",
                style = TextStyle(color = secondaryText, fontSize = 10.sp),
            )
        }
    }
}

@Composable
private fun AssetRow(
    label: String,
    summary: AssetSummary,
    cardColor: ColorProvider,
    primaryText: ColorProvider,
    secondaryText: ColorProvider,
    positiveColor: ColorProvider,
    negativeColor: ColorProvider,
) {
    val pnlColor = if (summary.pnlEur >= 0.0) positiveColor else negativeColor
    Row(
        modifier = GlanceModifier
            .fillMaxWidth()
            .background(cardColor)
            .cornerRadius(8.dp)
            .padding(horizontal = 8.dp, vertical = 5.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            text = label,
            style = TextStyle(
                color = secondaryText,
                fontSize = 12.sp,
                fontWeight = FontWeight.Medium,
            ),
        )
        Spacer(modifier = GlanceModifier.defaultWeight())
        Text(
            text = Formatters.eur(summary.value),
            style = TextStyle(
                color = primaryText,
                fontSize = 12.sp,
                fontWeight = FontWeight.Bold,
            ),
        )
        Spacer(modifier = GlanceModifier.width(6.dp))
        Text(
            text = Formatters.signedPct(summary.pnlPct),
            style = TextStyle(
                color = pnlColor,
                fontSize = 11.sp,
                fontWeight = FontWeight.Medium,
            ),
        )
    }
}
