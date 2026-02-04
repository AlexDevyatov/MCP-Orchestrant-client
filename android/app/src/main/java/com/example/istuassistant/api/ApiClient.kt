package com.example.istuassistant.api

import com.google.gson.GsonBuilder
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory

/**
 * Клиент Retrofit для бэкенда.
 * Для эмулятора: 10.0.2.2:8000 — это localhost:8000 на хосте.
 */
object ApiClient {
    val instance: PipelineApi by lazy {
        val gson = GsonBuilder().setLenient().create()
        Retrofit.Builder()
            .baseUrl("http://192.168.1.138:8000/")
            .addConverterFactory(GsonConverterFactory.create(gson))
            .build()
            .create(PipelineApi::class.java)
    }
}
