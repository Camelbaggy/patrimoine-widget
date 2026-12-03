package com.patrimoine.widget

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.unit.dp
import androidx.glance.appwidget.updateAll
import com.patrimoine.widget.data.AssetSummary
import com.patrimoine.widget.data.PortfolioData
import com.patrimoine.widget.data.PortfolioPreferences
import com.patrimoine.widget.network.PortfolioApi
import com.patrimoine.widget.ui.theme.PatrimoineWidgetTheme
import com.patrimoine.widget.util.Formatters
import com.patrimoine.widget.widget.PortfolioWidget
import com.patrimoine.widget.worker.PortfolioWorker
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        PortfolioWorker.schedulePeriodic(applicationContext)
        setContent {
            PatrimoineWidgetTheme {
                PortfolioScreen()
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun PortfolioScreen() {
    val context = LocalContext.current
    val prefs = remember { PortfolioPreferences(context) }
    val state by prefs.stateFlow.collectAsState(initial = null)
    val scope = rememberCoroutineScope()

    var apiUrl by remember { mutableStateOf("") }
    var bearerToken by remember { mutableStateOf("") }
    var showToken by remember { mutableStateOf(false) }
    var initialized by remember { mutableStateOf(false) }
    var isLoading by remember { mutableStateOf(false) }
    var statusMessage by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(state) {
        val current = state ?: return@LaunchedEffect
        if (!initialized) {
            apiUrl = current.config.apiUrl
            bearerToken = current.config.bearerToken
            initialized = true
        }
    }

    fun fetchNow(url: String, token: String, forceRefresh: Boolean) {
        if (url.isBlank() || token.isBlank()) {
            statusMessage = "Renseignez l'URL et le token Bearer."
            return
        }
        scope.launch {
            isLoading = true
            statusMessage = null
            try {
                prefs.saveConfig(url, token)
                PortfolioWorker.schedulePeriodic(context)
                val data = PortfolioApi.create(url.trim(), token.trim())
                    .getPortfolio(forceRefresh = forceRefresh)
                prefs.savePortfolio(data)
                PortfolioWidget().updateAll(context)
            } catch (e: Exception) {
                val msg = e.message ?: "Erreur lors de l'appel API"
                prefs.saveError(msg)
                statusMessage = msg
            } finally {
                isLoading = false
            }
        }
    }

    Scaffold(
        topBar = {
            TopAppBar(title = { Text("Patrimoine Widget") })
        },
    ) { innerPadding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding)
                .padding(16.dp)
                .verticalScroll(rememberScrollState()),
            verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            PortfolioSummaryCard(
                portfolio = state?.portfolio,
                isLoading = isLoading,
                error = statusMessage ?: state?.lastError,
                onRefresh = { fetchNow(apiUrl, bearerToken, forceRefresh = true) },
            )

            Card(modifier = Modifier.fillMaxWidth()) {
                Column(
                    modifier = Modifier.padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp),
                ) {
                    Text(
                        text = "Configuration API",
                        style = MaterialTheme.typography.titleMedium,
                        fontWeight = FontWeight.Bold,
                    )
                    OutlinedTextField(
                        value = apiUrl,
                        onValueChange = { apiUrl = it },
                        label = { Text("URL du backend") },
                        placeholder = { Text("http://192.168.1.10:8000/") },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth(),
                    )
                    OutlinedTextField(
                        value = bearerToken,
                        onValueChange = { bearerToken = it },
                        label = { Text("Token Bearer") },
                        singleLine = true,
                        visualTransformation = if (showToken) {
                            VisualTransformation.None
                        } else {
                            PasswordVisualTransformation()
                        },
                        trailingIcon = {
                            TextButton(onClick = { showToken = !showToken }) {
                                Text(if (showToken) "Masquer" else "Afficher")
                            }
                        },
                        modifier = Modifier.fillMaxWidth(),
                    )
                    Button(
                        onClick = { fetchNow(apiUrl, bearerToken, forceRefresh = true) },
                        enabled = !isLoading,
                        modifier = Modifier.fillMaxWidth(),
                    ) {
                        Text("Enregistrer et actualiser")
                    }
                }
            }
        }
    }
}

@Composable
private fun PortfolioSummaryCard(
    portfolio: PortfolioData?,
    isLoading: Boolean,
    error: String?,
    onRefresh: () -> Unit,
) {
    val positiveColor = Color(0xFF16A34A)
    val negativeColor = Color(0xFFDC2626)

    Card(modifier = Modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier.padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(
                    text = "Portefeuille",
                    style = MaterialTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold,
                )
                if (isLoading) {
                    CircularProgressIndicator(modifier = Modifier.height(24.dp))
                } else {
                    OutlinedButton(onClick = onRefresh) {
                        Text("Actualiser")
                    }
                }
            }

            if (portfolio != null) {
                val dailyColor = if (portfolio.dailyChangePct >= 0.0) positiveColor else negativeColor
                Row(
                    verticalAlignment = Alignment.Bottom,
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    Text(
                        text = Formatters.eur(portfolio.totalEur),
                        style = MaterialTheme.typography.headlineMedium,
                        fontWeight = FontWeight.Bold,
                    )
                    Text(
                        text = Formatters.signedPct(portfolio.dailyChangePct),
                        style = MaterialTheme.typography.titleMedium,
                        color = dailyColor,
                        fontWeight = FontWeight.SemiBold,
                    )
                }

                HorizontalDivider()

                AssetDetailRow("PEA Fortuneo", portfolio.pea, positiveColor, negativeColor)
                AssetDetailRow("Crypto", portfolio.crypto, positiveColor, negativeColor)

                Spacer(modifier = Modifier.height(2.dp))
                Text(
                    text = "Dernière mise à jour : ${Formatters.updatedAt(portfolio.updatedAt)}",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                )
            } else {
                Text(
                    text = "Aucune donnée chargée.",
                    style = MaterialTheme.typography.bodyMedium,
                )
            }

            if (!error.isNullOrBlank()) {
                Text(
                    text = error,
                    style = MaterialTheme.typography.bodySmall,
                    color = negativeColor,
                )
            }
        }
    }
}

@Composable
private fun AssetDetailRow(
    label: String,
    summary: AssetSummary,
    positiveColor: Color,
    negativeColor: Color,
) {
    val pnlColor = if (summary.pnlEur >= 0.0) positiveColor else negativeColor
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            text = label,
            style = MaterialTheme.typography.bodyLarge,
            fontWeight = FontWeight.Medium,
        )
        Column(horizontalAlignment = Alignment.End) {
            Text(
                text = Formatters.eur(summary.value),
                style = MaterialTheme.typography.bodyLarge,
                fontWeight = FontWeight.Bold,
            )
            Text(
                text = "${Formatters.signedEur(summary.pnlEur)} (${Formatters.signedPct(summary.pnlPct)})",
                style = MaterialTheme.typography.bodySmall,
                color = pnlColor,
            )
        }
    }
}
