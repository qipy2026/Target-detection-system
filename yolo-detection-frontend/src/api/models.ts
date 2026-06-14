import request from './request'

export interface ModelInfo {
  name: string
  path: string
  loaded: boolean
  exists: boolean
}

export const modelApi = {
  getModels() {
    return request.get<{ models: ModelInfo[]; count: number }>('/models/')
  },
}
