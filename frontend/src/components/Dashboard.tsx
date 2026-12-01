import {ArrowDownRight,ArrowUpRight,Database,Info,Play,ShieldCheck} from 'lucide-react'
import {CartesianGrid,Legend,Line,LineChart,ResponsiveContainer,Tooltip,XAxis,YAxis} from 'recharts'
import type {Assessment,KiiObject,Mode} from '../types'
import {Empty,formatPercent,formatScore,hasInsufficientData,hasPartialScore,PageTitle,Progress} from './UI'

const colors:Record<string,string>={score:'#2563eb',R1:'#7896c8',R2:'#8b5cf6',R3:'#e08b32',R4:'#16a085'}

export function Dashboard({object,history,mode,setMode,run,busy}:{object:KiiObject;history:Assessment[];mode:Mode;setMode:(m:Mode)=>void;run:()=>void;busy:boolean}){
 const sameMode=history.filter(a=>a.mode===mode)
 const latest=sameMode.at(-1)
 const title=<PageTitle eyebrow="Текущий объект" title={object.name} description={object.type} actions={<>
   <div className="mode-switch">
    <button className={mode==='extended'?'selected':''} aria-pressed={mode==='extended'} onClick={()=>setMode('extended')} disabled={busy}>Расширенная оценка</button>
    <button className={mode==='fstec'?'selected':''} aria-pressed={mode==='fstec'} onClick={()=>setMode('fstec')} disabled={busy}>ФСТЭК</button>
   </div>
   <button className="btn primary" onClick={run} disabled={busy}><Play size={17}/>{busy?'Расчёт…':'Запустить оценку'}</button>
 </>}/>
 if(!latest)return <>{title}<Empty title="Оценок в этом режиме пока нет" description="Запустите оценку или импортируйте данные из раздела «Оценка»."/></>

 const chart=sameMode.map(a=>({
   id:a.id,
   score:hasInsufficientData(a)&&a.coverage===0?null:a.score,
   ...Object.fromEntries(a.blocks.map(b=>[b.block,b.score])),
 }))
 const chartAssessments=new Map(sameMode.map(a=>[a.id,a]))
 const chartLabel=(id:number,withTime=false)=>{
   const a=chartAssessments.get(id)
   if(!a)return ''
   const label=a.label||'Оценка'
   const partial=hasPartialScore(a)?' *':''
   if(withTime)return `${label}${partial} · ${new Date(a.created_at).toLocaleString('ru-RU')}`
   return `${label.length>14?`${label.slice(0,13)}…`:label}${partial}`
 }
 const previous=sameMode.at(-2)
 const observed=latest.blocks.reduce((sum,b)=>sum+b.observed_count,0)
 const applicable=latest.blocks.reduce((sum,b)=>sum+b.applicable_count,0)
 const insufficient=hasInsufficientData(latest)
 const partial=hasPartialScore(latest)
 const tone: 'green'|'amber'|'red' = mode==='fstec'
   ? (latest.score===1?'green':latest.score>.75?'amber':'red')
   : (insufficient?'amber':latest.score>=.8?'green':latest.score>=.6?'amber':'red')
 const scoreLabel=mode==='fstec'?'Показатель КЗИ':partial?'Частичный индекс защищённости':'Индекс защищённости'
 return <>
  {title}
  {mode==='fstec'&&<div className="research-note mode-note"><Info size={19}/><div><b>Нормативный профиль ФСТЭК 11.11.2025</b><p>Расчёт использует 16 частных показателей и официальную шкалу КЗИ. Специальные правила обнуления групп по результатам повторных нарушений и испытаний не выводятся автоматически без отдельного подтверждённого события.</p></div></div>}
  <section className="hero-grid">
   <article className="card score-card"><div className="card-heading"><span className="icon-chip blue"><ShieldCheck size={20}/></span><span className={`tag ${tone}`}>{latest.status_label}</span></div><span className="metric-label">{scoreLabel}</span><div className="big-score">{formatScore(latest.score)}</div><Progress value={latest.score} tone={tone}/><p>Расчётный профиль <b>{latest.profile_id}</b></p>
    {insufficient&&<p>{observed===0?'При отсутствии наблюдений расчёт возвращает техническое значение 0.':'Индекс рассчитан по наблюдаемым показателям.'} Для общей интерпретации нужна полнота от 75% и данные в каждом применимом блоке.</p>}
   </article>
   <article className="card score-card"><div className="card-heading"><span className="icon-chip pale"><Database size={20}/></span><span className="tag neutral">Доказательная база</span></div><span className="metric-label">Полнота данных</span><div className="big-score">{formatPercent(latest.coverage)}</div><Progress value={latest.coverage}/><p><b>{observed} из {applicable}</b> показателей подтверждены данными</p></article>
  </section>
  <section className="block-grid">{latest.blocks.map(block=>{const prev=previous?.blocks.find(b=>b.block===block.block)?.score;const delta=prev!=null&&block.score!=null?block.score-prev:null;return <article className="card block-card" key={block.block}><div><span className={`block-pill ${block.block.toLowerCase()}`}>{block.block}</span><span className={delta!=null&&delta>=0?'delta up':'delta down'}>{delta==null?'нет сравнения':<>{delta>=0?<ArrowUpRight size={14}/>:<ArrowDownRight size={14}/>} {Math.abs(delta).toFixed(2)}</>}</span></div><h3>{block.name}</h3><strong>{formatScore(block.score)}</strong><Progress value={block.score||0}/><small>{block.observed_count} из {block.applicable_count} показателей</small></article>})}</section>
  <section className="content-grid">
   <article className="card chart-card"><div className="section-title"><div><h2>Динамика защищённости</h2><p>Контрольные точки выбранного объекта и режима в порядке расчёта</p></div></div><div className="chart-wrap"><ResponsiveContainer width="100%" height="100%"><LineChart data={chart} margin={{top:8,right:12,left:-22,bottom:0}}><CartesianGrid stroke="#e9eef6" strokeDasharray="4 5" vertical={false}/><XAxis dataKey="id" tickFormatter={(id:number)=>chartLabel(id)} axisLine={false} tickLine={false}/><YAxis domain={[0,1]} axisLine={false} tickLine={false}/><Tooltip contentStyle={{borderRadius:12,border:'1px solid #e4eaf3',boxShadow:'0 8px 24px rgba(26,39,68,.08)'}} labelFormatter={(id:number)=>chartLabel(id,true)} formatter={(value:unknown)=>Number(value).toFixed(2)}/><Legend iconType="circle"/><Line type="monotone" dataKey="score" name={mode==='fstec'?'КЗИ':'Индекс'} stroke={colors.score} strokeWidth={3} dot={{r:4}}/>{['R1','R2','R3','R4'].map(k=><Line key={k} type="monotone" dataKey={k} stroke={colors[k]} strokeWidth={2} dot={{r:3}}/>)}</LineChart></ResponsiveContainer></div>{sameMode.some(hasPartialScore)&&<p className="chart-note">* Частичный индекс. При отсутствии наблюдений значение на графике пропущено.</p>}</article>
   <article className="card weak-card"><div className="section-title"><div><h2>Что требует внимания</h2><p>{mode==='fstec'?'Неподтвержденные нормативные показатели':'Показатели с наибольшим условным дефицитом'}</p></div></div><div className="weak-list">{latest.recommendations.slice(0,4).map((rec,i)=><div className="weak-item" key={rec.metric_id}><span className={`rank ${i===0?'critical':''}`}>{i+1}</span><div><b>{rec.problem}</b><span>{rec.block} · значение {formatScore(rec.current_value)}</span></div><span className="impact">{rec.impact.toFixed(3)}</span></div>)}</div></article>
  </section>
 </>
}
