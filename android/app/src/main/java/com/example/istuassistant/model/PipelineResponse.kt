package com.example.istuassistant.model

import com.google.gson.annotations.SerializedName

/**
 * Ответ пайплайна: статус, суммаризация, путь к файлу, число источников.
 */
data class PipelineResponse(
    val status: String,
    val summary: String,
    @SerializedName("saved_to") val saved_to: String,
    @SerializedName("sources_found") val sources_found: Int,
    val query: String
)
