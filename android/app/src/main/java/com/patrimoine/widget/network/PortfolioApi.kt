package com.patrimoine.widget.network

import com.patrimoine.widget.data.PortfolioData
import okhttp3.Interceptor
import okhttp3.OkHttpClient
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.GET
import retrofit2.http.Query
import java.util.concurrent.TimeUnit

interface PortfolioApi {
    @GET("api/portfolio")
    suspend fun getPortfolio(
        @Query("force_refresh") forceRefresh: Boolean = false,
    ): PortfolioData

    companion object {
        fun create(baseUrl: String, bearerToken: String): PortfolioApi {
            val normalizedUrl = if (baseUrl.endsWith("/")) baseUrl else "$baseUrl/"
            val authInterceptor = Interceptor { chain ->
                val request = chain.request().newBuilder()
                    .header("Authorization", "Bearer $bearerToken")
                    .build()
                chain.proceed(request)
            }
            val client = OkHttpClient.Builder()
                .addInterceptor(authInterceptor)
                .connectTimeout(15, TimeUnit.SECONDS)
                .readTimeout(20, TimeUnit.SECONDS)
                .build()

            return Retrofit.Builder()
                .baseUrl(normalizedUrl)
                .client(client)
                .addConverterFactory(GsonConverterFactory.create())
                .build()
                .create(PortfolioApi::class.java)
        }
    }
}
