import {CheckCircle2,FileJson,FileSpreadsheet,UploadCloud} from 'lucide-react'
import {useRef,useState} from 'react'
import {api} from '../api'
import type {Mode} from '../types'
import {PageTitle} from './UI'

type Preview={recognized:number;unknown:string[];errors:{message:string}[];confirmed:boolean}
export function ImportPage({objectId,profileId,mode,onDone,onError}:{objectId:number;profileId:string;mode:Mode;onDone:(message:string)=>Promise<void>;onError:(message:string)=>void}){
 const input=useRef<HTMLInputElement>(null)
 const [drag,setDrag]=useState(false)
 const [file,setFile]=useState<File|null>(null)
 const [content,setContent]=useState('')
 const [preview,setPreview]=useState<Preview|null>(null)
 const [busy,setBusy]=useState(false)
 const hasDemos=profileId==='gas_transport'
 const read=async(f:File)=>{setFile(f);setContent(await f.text());setPreview(null)}
 const inspect=async()=>{
   if(!file)return
   setBusy(true)
   try{setPreview(await api.importPreview(objectId,content,file.name.endsWith('.json')?'json':'csv',mode))}
   catch(e){onError(e instanceof Error?e.message:'Не удалось проверить файл')}
   finally{setBusy(false)}
 }
 const confirm=async()=>{
   if(!file)return
   setBusy(true)
   try{
     const kind=file.name.endsWith('.json')?'json':'csv'
     const result=await api.importPreview(objectId,content,kind,mode,true)
     if(!result.confirmed)throw new Error(result.errors.map(item=>item.message).join(' · ')||'Импорт не подтверждён')
     await api.assess(objectId,mode,`Импорт ${file.name}`)
     await onDone(`Импортировано: ${file.name}`);setPreview(null);setFile(null)
   }catch(e){onError(e instanceof Error?e.message:'Ошибка импорта')}
   finally{setBusy(false)}
 }
 const demo=async(snapshot:string)=>{
   setBusy(true)
   try{
     const r=await api.demo(objectId,snapshot,mode)
     await api.assess(objectId,mode,r.loaded)
     await onDone(`Набор ${r.loaded} (${mode==='fstec'?'ФСТЭК':'Extended'}) загружен и рассчитан`)
   }catch(e){onError(e instanceof Error?e.message:'Не удалось загрузить демонстрационный набор')}
   finally{setBusy(false)}
 }
 return <><PageTitle eyebrow="Новая контрольная точка" title="Загрузка данных" description={`Профиль импорта: ${mode==='fstec'?'ФСТЭК 11.11.2025':profileId}`} actions={hasDemos&&<button className="btn primary" onClick={()=>demo('t0')} disabled={busy}><FileSpreadsheet size={17}/>Загрузить тестовый набор T0</button>}/>
 <div className="assessment-layout"><section className="card import-card"><div className={`dropzone ${drag?'dragging':''}`} onDragOver={e=>{e.preventDefault();setDrag(true)}} onDragLeave={()=>setDrag(false)} onDrop={e=>{e.preventDefault();setDrag(false);const f=e.dataTransfer.files[0];if(f)read(f)}} onClick={()=>input.current?.click()}><input ref={input} type="file" accept=".csv,.json" hidden onChange={e=>e.target.files?.[0]&&read(e.target.files[0])}/><span className="upload-icon"><UploadCloud size={28}/></span><h3>{file?file.name:'Перетащите CSV или JSON'}</h3><p>{file?`${(file.size/1024).toFixed(1)} КБ · готов к проверке`:'или нажмите, чтобы выбрать файл на компьютере'}</p><span className="file-types"><FileSpreadsheet size={15}/> CSV <FileJson size={15}/> JSON</span></div><button className="btn primary full" disabled={!file||busy} onClick={e=>{e.stopPropagation();inspect()}}>{busy?'Проверяем…':'Проверить файл'}</button></section>
 {hasDemos&&<aside className="card demo-card"><h2>Демонстрационный эксперимент</h2><p>Снимок целиком заменяет текущие данные выбранного режима.</p>{[['t0','T0','Исходное состояние'],['t1','T1','Ухудшение показателей'],['t2','T2','После защитных мер'],['missing','Missing','Неполные данные']].map(([id,label,text])=><button key={id} onClick={()=>demo(id)} disabled={busy}><span>{label}</span><div><b>{text}</b><small>Загрузить и оценить</small></div></button>)}</aside>}</div>
 {preview&&<div className="card preview-card"><div className="section-title"><div><h2>Предварительная проверка</h2><p>Данные ещё не сохранены</p></div>{preview.errors.length===0&&<span className="tag green"><CheckCircle2 size={15}/> Формат корректен</span>}</div><div className="preview-stats"><div><b>{preview.recognized}</b><span>распознано</span></div><div><b>{preview.unknown.length}</b><span>неизвестно</span></div><div><b>{preview.errors.length}</b><span>ошибок</span></div></div>{preview.unknown.length>0&&<p className="inline-warning">Неизвестные идентификаторы: {preview.unknown.join(', ')}</p>}{preview.errors.length>0&&<p className="inline-error">{preview.errors.map(x=>x.message).join(' · ')}</p>}<div className="confirm-row"><span>После подтверждения текущие значения совпавших метрик будут обновлены.</span><button className="btn primary" onClick={confirm} disabled={busy||preview.errors.length>0}>Подтвердить импорт</button></div></div>}
 </>
}
