import type {ReactNode} from 'react'
import {AlertCircle,CheckCircle2,LoaderCircle,X} from 'lucide-react'
import type {Assessment} from '../types'

export const formatScore=(value:number|null|undefined)=>value==null?'—':value.toFixed(2)
const percentFormatter=new Intl.NumberFormat('ru-RU',{style:'percent',maximumFractionDigits:2})
export const formatPercent=(value:number|null|undefined)=>value==null?'—':percentFormatter.format(value)
export const hasInsufficientData=(assessment:Assessment)=>assessment.mode==='extended'&&assessment.status_label==='Недостаточно данных'
export const hasPartialScore=(assessment:Assessment)=>assessment.mode==='extended'&&(assessment.coverage<1||hasInsufficientData(assessment))

export function Progress({value,tone='blue'}:{value:number;tone?:'blue'|'green'|'amber'|'red'}){
 return <div className="progress"><span className={tone} style={{width:`${Math.max(0,Math.min(100,value*100))}%`}}/></div>
}
export function PageTitle({eyebrow,title,description,actions}:{eyebrow?:string;title:string;description?:string;actions?:ReactNode}){
 return <header className="page-title"><div>{eyebrow&&<span className="eyebrow">{eyebrow}</span>}<h1>{title}</h1>{description&&<p>{description}</p>}</div>{actions&&<div className="page-actions">{actions}</div>}</header>
}
export function Loading(){return <div className="state"><LoaderCircle className="spin" size={28}/><b>Загружаем данные</b><span>Это займёт несколько секунд</span></div>}
export function ErrorState({message,retry}:{message:string;retry:()=>void}){return <div className="state error"><AlertCircle size={30}/><b>Не удалось загрузить данные</b><span>{message}</span><button className="btn secondary" onClick={retry}>Повторить</button></div>}
export function Empty({title,description}:{title:string;description:string}){return <div className="state"><AlertCircle size={28}/><b>{title}</b><span>{description}</span></div>}
export function Toast({message,type='success',close}:{message:string;type?:'success'|'error';close:()=>void}){return <div className={`toast ${type}`}>{type==='success'?<CheckCircle2 size={19}/>:<AlertCircle size={19}/>}<span>{message}</span><button onClick={close}><X size={17}/></button></div>}

