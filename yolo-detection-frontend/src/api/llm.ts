import request from './request'

export const llmApi = {
  generateSummary(detectionId: number, language = 'zh') {
    return request.post('/llm/summary/', {
      detection_id: detectionId,
      language,
    })
  },

  askQuestion(question: string) {
    return request.post('/llm/qa/', { question })
  },

  generateReport(params: {
    start_date?: string
    end_date?: string
    type?: string
    language?: string
  }) {
    return request.post('/llm/report/', params)
  },

  getTaskResult(taskId: string) {
    return request.get(`/llm/task/${taskId}/`)
  },
}
