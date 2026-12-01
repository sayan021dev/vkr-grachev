import {useCallback,useEffect,useRef,useState} from 'react'
import {Bell,ChevronDown} from 'lucide-react'
import {api} from './api'
import {Dashboard} from './components/Dashboard'
import {ImportPage} from './components/ImportPage'
import {MetricsPage} from './components/MetricsPage'
import {HistoryPage,ObjectPage,ObjectsList,RecommendationsPage,SettingsPage} from './components/OtherPages'
import {type Page,Sidebar} from './components/Sidebar'
import {Empty,ErrorState,Loading,Toast} from './components/UI'
import type {Assessment,AssessmentProfile,KiiObject,MetricRow,MetricValue,Mode} from './types'

type WorkspaceData={mode:Mode;history:Assessment[];metrics:MetricRow[]}
type ToastMessage={message:string;type:'success'|'error'}

export default function App(){
 const [objects,setObjects]=useState<KiiObject[]>([])
 const [profiles,setProfiles]=useState<AssessmentProfile[]>([])
 const [selectedId,setSelectedId]=useState<number|null>(null)
 const [error,setError]=useState('')

 const load=useCallback(async()=>{
   setError('')
   try{
     const [items,availableProfiles]=await Promise.all([api.objects(),api.profiles()])
     if(!items.length)throw new Error('Нет объектов для отображения')
     setObjects(items)
     setProfiles(availableProfiles)
   }catch(e){setError(e instanceof Error?e.message:'Неизвестная ошибка')}
 },[])

 useEffect(()=>{void load()},[load])

 const object=objects.find(item=>item.id===selectedId)??objects[0]
 if(error)return <div className="boot"><ErrorState message={error} retry={load}/></div>
 if(!object)return <div className="boot"><div className="brand-mark">К</div><Loading/></div>
 return <ObjectWorkspace key={object.id} object={object} objects={objects} select={setSelectedId}
   profile={profiles.find(item=>item.profile_id===object.profile_id)}/>
}

function ObjectWorkspace({object,objects,select,profile}:{
 object:KiiObject;objects:KiiObject[];select:(id:number)=>void;profile:AssessmentProfile|undefined
}){
 const [page,setPage]=useState<Page>('overview')
 const [data,setData]=useState<WorkspaceData|null>(null)
 const [mode,setMode]=useState<Mode>('extended')
 const activeMode=useRef<Mode>('extended')
 const [loading,setLoading]=useState(true)
 const [busy,setBusy]=useState(false)
 const [error,setError]=useState('')
 const [toast,setToast]=useState<ToastMessage|null>(null)

 const refresh=useCallback(async(isCurrent:()=>boolean=()=>true)=>{
   const [history,metrics]=await Promise.all([api.assessments(object.id),api.metrics(object.id,mode)])
   if(isCurrent()&&activeMode.current===mode)setData({mode,history,metrics})
 },[object.id,mode])

 useEffect(()=>{
   let current=true
   setLoading(true)
   setError('')
   refresh(()=>current).catch(e=>{
     if(current)setError(e instanceof Error?e.message:'Не удалось загрузить данные объекта')
   }).finally(()=>{
     if(current)setLoading(false)
   })
   return ()=>{current=false}
 },[refresh])

 const selectMode=(nextMode:Mode)=>{
   activeMode.current=nextMode
   setMode(nextMode)
 }

 const showError=(message:string)=>setToast({message,type:'error'})
 const run=async()=>{
   setBusy(true)
   try{
     await api.assess(object.id,mode)
     await refresh()
     setToast({message:`Оценка ${mode==='extended'?'Extended':'ФСТЭК'} выполнена`,type:'success'})
   }catch(e){showError(e instanceof Error?e.message:'Ошибка расчёта')}
   finally{setBusy(false)}
 }

 const saveMetric=async(value:MetricValue)=>{
   try{
     await api.updateMetric(object.id,value)
     await refresh()
     setToast({message:'Значение и доказательство сохранены',type:'success'})
   }catch(e){
     showError(e instanceof Error?e.message:'Ошибка сохранения')
     throw e
   }
 }

 const afterImport=async(message:string)=>{
   await refresh()
   if(activeMode.current!==mode)return
   setToast({message,type:'success'})
   setPage('overview')
 }

 const current=data?.mode===mode?data:null
 const retry=async()=>{
   try{
     await refresh()
     setError('')
   }catch(e){setError(e instanceof Error?e.message:'Не удалось загрузить данные объекта')}
 }
 return <div className="app-shell"><Sidebar page={page} onChange={setPage}/><main className="main">
  <div className="topbar"><span>Исследовательский контур <b>/</b> {object.name}</span><div><button className="icon-button" aria-label="Уведомления"><Bell size={18}/><i/></button><button className="profile-button"><span>СГ</span><div><b>Исследователь</b><small>Локальный профиль</small></div><ChevronDown size={16}/></button></div></div>
  <div className="workspace">
   {page==='objects'&&<ObjectsList objects={objects} selectedId={object.id} select={select} open={()=>setPage('objects-detail')}/>}
   {page==='objects-detail'&&<ObjectPage object={object}/>}
   {page==='assessment'&&<ImportPage key={mode} objectId={object.id} profileId={object.profile_id} mode={mode} onDone={afterImport} onError={showError}/>}
   {page==='settings'&&<SettingsPage profile={profile}/>}
   {['overview','metrics','recommendations','history'].includes(page)&&(
     error?<ErrorState message={error} retry={retry}/>:loading||!current?<Loading/>:<>
       {page==='overview'&&<Dashboard object={object} history={current.history} mode={mode} setMode={selectMode} run={run} busy={busy}/>}
       {page==='metrics'&&<MetricsPage key={mode} rows={current.metrics} mode={mode} onSave={saveMetric}/>}
       {page==='recommendations'&&<RecommendationsPage items={current.history.filter(a=>a.mode===mode).at(-1)?.recommendations??[]}/>}
       {page==='history'&&(current.history.length?<HistoryPage history={current.history}/>:<Empty title="Оценок пока нет" description="Запустите первую оценку в обзоре объекта."/>)}
     </>
   )}
  </div></main>{toast&&<Toast message={toast.message} type={toast.type} close={()=>setToast(null)}/>}</div>
}
