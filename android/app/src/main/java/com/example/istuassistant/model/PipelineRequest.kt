package com.example.istuassistant.model

import com.google.gson.annotations.SerializedName

/**
 * Запрос на запуск пайплайна.
 */
data class PipelineRequest(
    val query: String,
    @SerializedName("filename") val filename: String = "result"
)
