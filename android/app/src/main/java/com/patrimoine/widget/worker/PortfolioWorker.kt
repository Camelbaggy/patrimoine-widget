package com.patrimoine.widget.worker

import android.content.Context
import androidx.glance.appwidget.updateAll
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.ExistingWorkPolicy
import androidx.work.NetworkType
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import androidx.work.workDataOf
import com.patrimoine.widget.data.PortfolioPreferences
import com.patrimoine.widget.network.PortfolioApi
import com.patrimoine.widget.widget.PortfolioWidget
import java.util.concurrent.TimeUnit

class PortfolioWorker(
    appContext: Context,
    params: WorkerParameters,
) : CoroutineWorker(appContext, params) {

    override suspend fun doWork(): Result {
        val prefs = PortfolioPreferences(applicationContext)
        val config = prefs.getState().config

        if (config.apiUrl.isBlank() || config.bearerToken.isBlank()) {
            prefs.saveError("Configuration API manquante")
            PortfolioWidget().updateAll(applicationContext)
            return Result.failure()
        }

        return try {
            val forceRefresh = inputData.getBoolean(KEY_FORCE_REFRESH, false)
            val api = PortfolioApi.create(config.apiUrl, config.bearerToken)
            val portfolio = api.getPortfolio(forceRefresh = forceRefresh)
            prefs.savePortfolio(portfolio)
            PortfolioWidget().updateAll(applicationContext)
            Result.success()
        } catch (e: Exception) {
            prefs.saveError(e.message ?: "Erreur réseau")
            PortfolioWidget().updateAll(applicationContext)
            if (runAttemptCount < 2) Result.retry() else Result.failure()
        }
    }

    companion object {
        private const val PERIODIC_WORK_NAME = "portfolio_periodic_refresh"
        private const val IMMEDIATE_WORK_NAME = "portfolio_immediate_refresh"
        private const val KEY_FORCE_REFRESH = "force_refresh"

        fun schedulePeriodic(context: Context) {
            val constraints = Constraints.Builder()
                .setRequiredNetworkType(NetworkType.CONNECTED)
                .build()

            val request = PeriodicWorkRequestBuilder<PortfolioWorker>(
                15L,
                TimeUnit.MINUTES,
            )
                .setConstraints(constraints)
                .build()

            WorkManager.getInstance(context).enqueueUniquePeriodicWork(
                PERIODIC_WORK_NAME,
                ExistingPeriodicWorkPolicy.KEEP,
                request,
            )
        }

        fun enqueueImmediate(context: Context, forceRefresh: Boolean = true) {
            val constraints = Constraints.Builder()
                .setRequiredNetworkType(NetworkType.CONNECTED)
                .build()

            val request = OneTimeWorkRequestBuilder<PortfolioWorker>()
                .setConstraints(constraints)
                .setInputData(workDataOf(KEY_FORCE_REFRESH to forceRefresh))
                .build()

            WorkManager.getInstance(context).enqueueUniqueWork(
                IMMEDIATE_WORK_NAME,
                ExistingWorkPolicy.REPLACE,
                request,
            )
        }
    }
}
