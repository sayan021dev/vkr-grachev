import {BarChart3,Box,ClipboardCheck,Gauge,History,Settings2,ShieldCheck,SlidersHorizontal} from 'lucide-react'

export type Page = 'overview'|'objects'|'objects-detail'|'assessment'|'metrics'|'recommendations'|'history'|'settings'
const items:{id:Exclude<Page,'objects-detail'>;label:string;icon:typeof Gauge}[]=[
  {id:'overview',label:'Обзор',icon:Gauge},{id:'objects',label:'Объекты',icon:Box},{id:'assessment',label:'Оценка',icon:ClipboardCheck},
  {id:'metrics',label:'Метрики',icon:SlidersHorizontal},{id:'recommendations',label:'Рекомендации',icon:ShieldCheck},{id:'history',label:'История',icon:History},{id:'settings',label:'Настройки',icon:Settings2},
]
export function Sidebar({page,onChange}:{page:Page;onChange:(page:Page)=>void}){
 return <aside className="sidebar">
   <div className="brand"><span className="brand-mark"><BarChart3 size={22}/></span><span><b>КИИ Контроль</b><small>Оценка защищенности</small></span></div>
   <nav>{items.map(({id,label,icon:Icon})=>{const active=page===id||(id==='objects'&&page==='objects-detail');return <button key={id} className={active?'nav-item active':'nav-item'} onClick={()=>onChange(id)}><Icon size={19}/><span>{label}</span></button>})}</nav>
   <div className="prototype"><span className="status-dot"/><div><b>Исследовательский прототип</b><small>Версия 0.2.0</small></div></div>
 </aside>
}
