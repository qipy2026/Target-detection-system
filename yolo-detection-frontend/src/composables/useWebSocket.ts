import { ref, onUnmounted } from 'vue'
import { useAuthStore } from '@/stores/auth'

interface DetectionMessage {
  type: 'detection_result' | 'error' | 'config_ack'
  detections?: Array<{
    label: string
    confidence: number
    bbox: [number, number, number, number]
  }>
  count?: number
  error?: string
  message?: string
}

export function useWebSocket() {
  const ws = ref<WebSocket | null>(null)
  const isConnected = ref(false)
  const lastResult = ref<DetectionMessage | null>(null)

  function connect() {
    const authStore = useAuthStore()
    if (!authStore.token) {
      console.error('No auth token available')
      return
    }

    const wsBase = import.meta.env.VITE_WS_BASE_URL || 'ws://localhost:5173/ws'
    const url = `${wsBase}/camera/?token=${authStore.token}`

    ws.value = new WebSocket(url)

    ws.value.onopen = () => {
      isConnected.value = true
      console.log('WebSocket connected')
    }

    ws.value.onmessage = (event) => {
      try {
        const data: DetectionMessage = JSON.parse(event.data)
        lastResult.value = data
      } catch (e) {
        console.error('Failed to parse WebSocket message:', e)
      }
    }

    ws.value.onclose = () => {
      isConnected.value = false
      console.log('WebSocket disconnected')
    }

    ws.value.onerror = (error) => {
      console.error('WebSocket error:', error)
      isConnected.value = false
    }
  }

  function sendFrame(frame: string, model: string, conf: number) {
    if (ws.value?.readyState === WebSocket.OPEN) {
      ws.value.send(
        JSON.stringify({
          type: 'frame',
          frame,
          model,
          conf,
        })
      )
    }
  }

  function sendConfig(model: string, conf: number) {
    if (ws.value?.readyState === WebSocket.OPEN) {
      ws.value.send(
        JSON.stringify({
          type: 'config',
          model,
          conf,
        })
      )
    }
  }

  function disconnect() {
    if (ws.value) {
      ws.value.close()
      ws.value = null
    }
    isConnected.value = false
    lastResult.value = null
  }

  onUnmounted(() => {
    disconnect()
  })

  return {
    isConnected,
    lastResult,
    connect,
    sendFrame,
    sendConfig,
    disconnect,
  }
}
