import request from './request'

export interface DetectionParams {
  model?: string
  conf?: number
  iou?: number
}

export const detectionApi = {
  // Image detection
  detectImage(file: File, params: DetectionParams = {}) {
    const formData = new FormData()
    formData.append('image', file)
    if (params.model) formData.append('model', params.model)
    if (params.conf !== undefined) formData.append('conf', String(params.conf))
    if (params.iou !== undefined) formData.append('iou', String(params.iou))
    return request.post('/detection/image/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 60000,
    })
  },

  // Video detection (async)
  detectVideo(file: File, params: DetectionParams = {}) {
    const formData = new FormData()
    formData.append('video', file)
    if (params.model) formData.append('model', params.model)
    if (params.conf !== undefined) formData.append('conf', String(params.conf))
    if (params.iou !== undefined) formData.append('iou', String(params.iou))
    return request.post('/detection/video/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 120000,
    })
  },

  // History
  getHistory(params?: { page?: number; type?: string; status?: string; search?: string }) {
    return request.get('/detection/history/', { params })
  },

  getHistoryDetail(id: number) {
    return request.get(`/detection/history/${id}/`)
  },

  deleteHistory(id: number) {
    return request.delete(`/detection/history/${id}/`)
  },

  batchDeleteHistory(ids: number[]) {
    return request.post('/detection/history/batch_delete/', { ids })
  },

  getStats() {
    return request.get('/detection/history/stats/')
  },
}
