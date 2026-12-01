import type { Assessment, AssessmentProfile, KiiObject, MetricRow, MetricValue, Mode } from './types'

const request = async <T,>(path:string, options?:RequestInit):Promise<T> => {
  const response = await fetch(path,{headers:{'Content-Type':'application/json',...(options?.headers||{})},...options})
  if(!response.ok){
    const body=await response.json().catch(()=>({detail:'Ошибка запроса'}))
    const detail=typeof body.detail==='string'?body.detail:JSON.stringify(body.detail||body)
    throw new Error(detail||'Ошибка запроса')
  }
  return response.json()
}

export const api = {
  objects:()=>request<KiiObject[]>('/api/objects'),
  object:(id:number)=>request<KiiObject>(`/api/objects/${id}`),
  profiles:()=>request<AssessmentProfile[]>('/api/profiles'),
  metrics:(id:number,mode:Mode)=>request<MetricRow[]>(`/api/objects/${id}/metrics?mode=${mode}`),
  updateMetric:(objectId:number,value:MetricValue)=>request<MetricValue>(`/api/objects/${objectId}/metrics/${value.metric_id}`,{method:'PUT',body:JSON.stringify(value)}),
  assessments:(id:number)=>request<Assessment[]>(`/api/objects/${id}/assessments`),
  assess:(id:number,mode:Mode,label?:string)=>request<Assessment>('/api/assessments',{method:'POST',body:JSON.stringify({object_id:id,mode,label})}),
  demo:(id:number,snapshot:string,mode:Mode)=>request<{loaded:string;metrics:number;mode:Mode}>(`/api/demo/load/${snapshot}?object_id=${id}&mode=${mode}`,{method:'POST'}),
  importPreview:(id:number,content:string,kind:'csv'|'json',mode:Mode,confirm=false)=>request<{recognized:number;unknown:string[];errors:{message:string}[];confirmed:boolean}>(`/api/import/${kind}`,{method:'POST',body:JSON.stringify({object_id:id,content,mode,confirm})})
}
