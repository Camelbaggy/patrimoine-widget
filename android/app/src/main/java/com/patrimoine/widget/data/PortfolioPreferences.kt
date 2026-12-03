package com.patrimoine.widget.data

import android.content.Context
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import com.google.gson.Gson
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.map

private val Context.dataStore by preferencesDataStore(name = "patrimoine_prefs")

data class PortfolioConfig(
    val apiUrl: String,
    val bearerToken: String,
)

data class PortfolioState(
    val config: PortfolioConfig,
    val portfolio: PortfolioData?,
    val lastError: String?,
)

class PortfolioPreferences(private val context: Context) {

    private val gson = Gson()

    val stateFlow: Flow<PortfolioState> = context.dataStore.data.map { prefs ->
        val config = PortfolioConfig(
            apiUrl = prefs[KEY_API_URL].orEmpty(),
            bearerToken = prefs[KEY_BEARER_TOKEN].orEmpty(),
        )
        val portfolio = prefs[KEY_PORTFOLIO_JSON]?.let { json ->
            runCatching { gson.fromJson(json, PortfolioData::class.java) }.getOrNull()
        }
        PortfolioState(
            config = config,
            portfolio = portfolio,
            lastError = prefs[KEY_LAST_ERROR],
        )
    }

    suspend fun getState(): PortfolioState = stateFlow.first()

    suspend fun saveConfig(apiUrl: String, bearerToken: String) {
        context.dataStore.edit { prefs ->
            prefs[KEY_API_URL] = apiUrl.trim()
            prefs[KEY_BEARER_TOKEN] = bearerToken.trim()
        }
    }

    suspend fun savePortfolio(data: PortfolioData) {
        context.dataStore.edit { prefs ->
            prefs[KEY_PORTFOLIO_JSON] = gson.toJson(data)
            prefs.remove(KEY_LAST_ERROR)
        }
    }

    suspend fun saveError(message: String) {
        context.dataStore.edit { prefs ->
            prefs[KEY_LAST_ERROR] = message
        }
    }

    private companion object {
        val KEY_API_URL = stringPreferencesKey("api_url")
        val KEY_BEARER_TOKEN = stringPreferencesKey("bearer_token")
        val KEY_PORTFOLIO_JSON = stringPreferencesKey("portfolio_json")
        val KEY_LAST_ERROR = stringPreferencesKey("last_error")
    }
}
