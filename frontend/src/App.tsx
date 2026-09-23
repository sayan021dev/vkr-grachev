import {useCallback,useEffect,useMemo,useState} from 'react'
import {Bell,ChevronDown} from 'lucide-react'
import {api} from './api'
import {Dashboard} from './components/Dashboard'
import {ImportPage} from './components/ImportPage'
import {MetricsPage} from './components/MetricsPage'
import {HistoryPage,ObjectPage,ObjectsList,RecommendationsPage,SettingsPage} from './components/OtherPages'
import {type Page,Sidebar} from './components/Sidebar'
import {ErrorState,Loading,Toast} from './components/UI'
import type {Assessment,KiiObject,MetricRow,MetricValue,Mode} from './types'

export default function App(){
 const [page,setPage]=useState<Page>('overview')
 const [object,setObject]=useState<KiiObject|null>(null)
 const [history,setHistory]=useState<Assessment[]>([])
 const [metrics,setMetrics]=useState<MetricRow[]>([])
 const [mode,setMode]=useState<Mode>('extended')
 const [loading,setLoading]=useState(true)
 const [busy,setBusy]=useState(false)
 const [error,setError]=useState('')
 const [toast,setToast]=useState<{message:string;type:'success'|'error'}|null>(null)

 const load=useCallback(async()=>{
   setLoading(true);setError('')
   try{
     const objects=await api.objects()
     if(!objects.length)throw new Error('Нет объектов для отображения')
     const obj=objects[0]
     const [assessments,metricRows]=await Promise.all([api.assessments(obj.id),api.metrics(obj.id,mode)])
     setObject(obj);setHistory(assessments);setMetrics(metricRows)
   }catch(e){setError(e instanceof Error?e.message:'Неизвестная ошибка')}
   finally{setLoading(false)}
 },[])

 useEffect(()=>{load()},[load])
 useEffect(()=>{
   if(!object)return
   api.metrics(object.id,mode).then(setMetrics).catch(e=>setToast({message:e instanceof Error?e.message:'Ошибка загрузки метрик',type:'error'}))
 },[object?.id,mode])

 const latest=useMemo(()=>[...history].reverse().find(a=>a.mode===mode)||null,[history,mode])
 const run=async()=>{
   if(!object)return
   setBusy(true)
   try{
     const result=await api.assess(object.id,mode)
     setHistory(prev=>[...prev,result])
     setMetrics(await api.metrics(object.id,mode))
     setToast({message:`Оценка ${mode==='extended'?'Extended':'ФСТЭК'} успешно выполнена`,type:'success'})
   }catch(e){setToast({message:e instanceof Error?e.message:'Ошибка расчёта',type:'error'})}
   finally{setBusy(false)}
 }
 const saveMetric=async(value:MetricValue)=>{
   if(!object)return
   try{
     await api.updateMetric(object.id,value)
     setMetrics(await api.metrics(object.id,mode))
     setToast({message:'Значение и доказательство сохранены',type:'success'})
   }catch(e){
     setToast({message:e instanceof Error?e.message:'Ошибка сохранения',type:'error'})
     throw e
   }
 }
 const afterImport=async(message:string)=>{
   if(!object)return
   const [a,m]=await Promise.all([api.assessments(object.id),api.metrics(object.id,mode)])
   setHistory(a);setMetrics(m);setToast({message,type:'success'});setPage('overview')
 }
 const showError=(message:string)=>setToast({message,type:'error'})

 if(loading)return <div className="boot"><div className="brand-mark">К</div><Loading/></div>
 if(error||!object)return <div className="boot"><ErrorState message={error||'Объект не найден'} retry={load}/></div>
 return <div className="app-shell"><Sidebar page={page} onChange={setPage}/><main className="main"><div className="topbar"><span>Исследовательский контур <b>/</b> {object.name}</span><div><button className="icon-button" aria-label="Уведомления"><Bell size={18}/><i/></button><button className="profile-button"><span>СГ</span><div><b>Исследователь</b><small>Локальный профиль</small></div><ChevronDown size={16}/></button></div></div><div className="workspace">
  {page==='overview'&&latest&&<Dashboard object={object} history={history} latest={latest} mode={mode} setMode={setMode} run={run} busy={busy}/>} 
  {page==='overview'&&!latest&&<ErrorState message="Для выбранного режима ещё нет оценки" retry={run}/>} 
  {page==='objects'&&<ObjectsList object={object} open={()=>setPage('objects-detail')}/>} 
  {page==='objects-detail'&&<ObjectPage object={object}/>} 
  {page==='assessment'&&<ImportPage objectId={object.id} mode={mode} onDone={afterImport} onError={showError}/>} 
  {page==='metrics'&&<MetricsPage rows={metrics} mode={mode} onSave={saveMetric}/>} 
  {page==='recommendations'&&latest&&<RecommendationsPage items={latest.recommendations}/>} 
  {page==='history'&&<HistoryPage history={history}/>} 
  {page==='settings'&&<SettingsPage/>}
 </div></main>{toast&&<Toast message={toast.message} type={toast.type} close={()=>setToast(null)}/>}</div>
}
