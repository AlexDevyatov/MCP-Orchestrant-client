package com.example.istuassistant

import android.os.Bundle
import android.view.View
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import androidx.lifecycle.lifecycleScope
import com.example.istuassistant.api.ApiClient
import com.example.istuassistant.databinding.ActivityMainBinding
import com.example.istuassistant.model.PipelineRequest
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

/**
 * Главный экран: ввод запроса, запуск пайплайна, отображение прогресса и результата.
 * Сохранение состояния при повороте экрана через onSaveInstanceState.
 */
class MainActivity : AppCompatActivity() {

    private lateinit var binding: ActivityMainBinding

    private var lastStatus: String = ""
    private var lastSummary: String = ""
    private var lastSavedTo: String = ""
    private var lastSourcesFound: Int = 0
    private var lastQuery: String = ""

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        binding = ActivityMainBinding.inflate(layoutInflater)
        setContentView(binding.root)
        setSupportActionBar(binding.toolbar)

        savedInstanceState?.let {
            lastStatus = it.getString(KEY_STATUS, "")
            lastSummary = it.getString(KEY_SUMMARY, "")
            lastSavedTo = it.getString(KEY_SAVED_TO, "")
            lastSourcesFound = it.getInt(KEY_SOURCES_FOUND, 0)
            lastQuery = it.getString(KEY_QUERY, "")
            it.getString(KEY_QUERY_EDIT)?.let { q -> binding.queryEdit.setText(q) }
            updateResultView()
        }

        binding.runButton.setOnClickListener { runPipeline() }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        outState.putString(KEY_STATUS, lastStatus)
        outState.putString(KEY_SUMMARY, lastSummary)
        outState.putString(KEY_SAVED_TO, lastSavedTo)
        outState.putInt(KEY_SOURCES_FOUND, lastSourcesFound)
        outState.putString(KEY_QUERY, lastQuery)
        outState.putString(KEY_QUERY_EDIT, binding.queryEdit.text?.toString().orEmpty())
    }

    private fun runPipeline() {
        val query = binding.queryEdit.text?.toString()?.trim().orEmpty()
        if (query.isEmpty()) {
            Toast.makeText(this, getString(R.string.error_empty_query), Toast.LENGTH_SHORT).show()
            return
        }

        binding.runButton.isEnabled = false
        binding.progressBar.visibility = View.VISIBLE
        setProgressText(getString(R.string.progress_search))

        lifecycleScope.launch {
            try {
                // Отображаем прогресс: при старте — «Ищем…»
                setProgressText(getString(R.string.progress_search))

                val response = withContext(Dispatchers.IO) {
                    ApiClient.instance.runPipeline(
                        PipelineRequest(query = query, filename = "result")
                    )
                }

                lastStatus = response.status
                lastSummary = response.summary
                lastSavedTo = response.saved_to
                lastSourcesFound = response.sources_found
                lastQuery = response.query
                updateResultView()
                if (response.status != "ok") {
                    Toast.makeText(
                        this@MainActivity,
                        response.summary.ifEmpty { getString(R.string.error_unknown, response.status) },
                        Toast.LENGTH_LONG
                    ).show()
                }
            } catch (e: Exception) {
                val msg = e.message ?: getString(R.string.error_unknown, e.toString())
                Toast.makeText(this@MainActivity, getString(R.string.error_network) + " " + msg, Toast.LENGTH_LONG).show()
                binding.resultText.visibility = View.GONE
            } finally {
                binding.progressBar.visibility = View.GONE
                binding.runButton.isEnabled = true
            }
        }
    }

    private fun setProgressText(text: String) {
        binding.resultText.visibility = View.VISIBLE
        binding.resultText.text = text
    }

    private fun updateResultView() {
        if (lastSummary.isEmpty() && lastSavedTo.isEmpty()) {
            binding.resultText.visibility = View.GONE
            return
        }
        binding.resultText.visibility = View.VISIBLE
        val sb = StringBuilder()
        if (lastSummary.isNotEmpty()) sb.append(lastSummary).append("\n\n")
        if (lastSavedTo.isNotEmpty()) sb.append("Сохранено: ").append(lastSavedTo).append("\n")
        sb.append("Источников: ").append(lastSourcesFound)
        binding.resultText.text = sb.toString()
    }

    companion object {
        private const val KEY_STATUS = "status"
        private const val KEY_SUMMARY = "summary"
        private const val KEY_SAVED_TO = "saved_to"
        private const val KEY_SOURCES_FOUND = "sources_found"
        private const val KEY_QUERY = "query"
        private const val KEY_QUERY_EDIT = "query_edit"
    }
}
