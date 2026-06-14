import { defineStore } from 'pinia'
import { ref } from 'vue'

export interface DetectionResult {
  label: string
  confidence: number
  bbox: [number, number, number, number]
}

export interface DetectionHistoryItem {
  id: number
  detection_type: string
  file_name: string
  target_count: number
  status: string
  model_name: string
  created_at: string
}

export const useDetectionStore = defineStore('detection', () => {
  const currentDetections = ref<DetectionResult[]>([])
  const currentAnnotatedUrl = ref<string>('')
  const currentHistoryId = ref<number | null>(null)
  const isLoading = ref(false)

  function setResults(detections: DetectionResult[], annotatedUrl: string, historyId: number) {
    currentDetections.value = detections
    currentAnnotatedUrl.value = annotatedUrl
    currentHistoryId.value = historyId
  }

  function clearResults() {
    currentDetections.value = []
    currentAnnotatedUrl.value = ''
    currentHistoryId.value = null
  }

  return {
    currentDetections,
    currentAnnotatedUrl,
    currentHistoryId,
    isLoading,
    setResults,
    clearResults,
  }
})
