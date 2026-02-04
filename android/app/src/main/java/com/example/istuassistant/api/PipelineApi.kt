package com.example.istuassistant.api

import com.example.istuassistant.model.PipelineRequest
import com.example.istuassistant.model.PipelineResponse
import retrofit2.http.Body
import retrofit2.http.POST

/**
 * API пайплайна бэкенда (POST /pipeline).
 */
interface PipelineApi {
    @POST("pipeline")
    suspend fun runPipeline(@Body request: PipelineRequest): PipelineResponse
}
