import {ArrowRight,Box,Building2,CheckCircle2,Database,FileText,Layers3,Network,ServerCog,ShieldAlert,SlidersHorizontal} from 'lucide-react'
import type {Assessment,AssessmentProfile,KiiObject,Recommendation} from '../types'
import {Empty,formatPercent,formatScore,hasPartialScore,PageTitle,Progress} from './UI'

export function ObjectPage({object}:{object:KiiObject}){return <><PageTitle eyebrow="Карточка объекта" title={object.name} description={object.description}/><section className="object-grid"><article className="card info-card"><h2>Общая информация</h2><dl><div><dt>Тип</dt><dd>{object.type}</dd></div><div><dt>Профиль</dt><dd><span className="code-pill">{object.profile_id}</span></dd></div><div><dt>Среда</dt><dd>{object.environment}</dd></div><div><dt>Статус стенда</dt><dd><span className="tag green">Синтетический</span></dd></div></dl></article><article className="card asset-card"><h2>Ключевые компоненты</h2><div>{object.assets.map(asset=><span key={asset}><ServerCog size={15}/>{asset}</span>)}</div></article></section><section className="card topology-card"><div className="section-title"><div><h2>Архитектура IT/OT</h2><p>Логическая схема сегментов без реальных адресов и чувствительных данных</p></div><span className="tag neutral"><Network size={15}/> Контролируемый контур</span></div><div className="topology">{object.topology.map((node,i)=><div className="topology-step" key={node}><span><Layers3 size={19}/></span><b>{node}</b>{i<object.topology.length-1&&<ArrowRight className="topology-arrow" size={20}/>}</div>)}</div></section></>}

export function RecommendationsPage({items}:{items:Recommendation[]}){return <><PageTitle eyebrow="Rule-based engine" title="Рекомендации" description="Правила учитывают вес показателя, его значение и полноту данных"/>{!items.length&&<Empty title="Рекомендаций по последней оценке нет" description="После расчёта здесь появятся действия для показателей, которые требуют внимания."/>}{items.length>0&&<><div className="recommendation-summary"><div className="card"><ShieldAlert/><span><b>{items.filter(i=>i.priority==='Высокий').length}</b>высокий приоритет</span></div><div className="card"><SlidersHorizontal/><span><b>{items.length}</b>действий предложено</span></div><div className="card"><FileText/><span><b>100%</b>объяснимые правила</span></div></div><div className="recommendations">{items.map(item=><article className="card recommendation" key={item.metric_id}><div className="recommendation-head"><span className={`priority ${item.priority==='Высокий'?'high':item.priority==='Средний'?'medium':'low'}`}>{item.priority} приоритет</span><span className={`block-pill ${item.block.toLowerCase()}`}>{item.block}</span></div><h2>{item.problem}</h2><p className="reason">{item.explanation}</p><div className="measure"><CheckCircle2 size={19}/><div><span>Рекомендуемое действие</span><p>{item.measure}</p></div></div><div className="recommendation-meta"><span><b>Источник</b>{item.source||'Не указан'}</span><span><b>Доказательство</b>{item.evidence||'Не приложено'}</span><span><b>Условный дефицит</b>{item.impact.toFixed(3)}</span><span><b>Привязка</b>{item.framework_reference||'—'}</span></div></article>)}</div></>}</>}

export function HistoryPage({history}:{history:Assessment[]}){return <><PageTitle eyebrow="Контрольные точки" title="История оценок" description="Сравнение режимов, состояния и полноты доказательной базы"/><div className="card timeline">{[...history].reverse().map((a,i)=><div className="timeline-row" key={a.id}><div className="timeline-marker"><span/>{i<history.length-1&&<i/>}</div><div className="timeline-date"><b>{a.label||'Оценка'}</b><span>{new Date(a.created_at).toLocaleString('ru-RU',{dateStyle:'medium',timeStyle:'short'})}</span></div><span className={`mode-badge ${a.mode}`}>{a.mode==='extended'?'Extended':'FSTEC'}</span><div className="timeline-score"><span>{a.mode==='fstec'?'КЗИ':hasPartialScore(a)?'Частичный индекс':'Индекс'}</span><b>{formatScore(a.score)}</b></div><div className="timeline-coverage"><span>Полнота {formatPercent(a.coverage)}</span><Progress value={a.coverage}/></div><span className="tag neutral">{a.status_label}</span></div>)}</div></>}

export function SettingsPage({profile}:{profile?:AssessmentProfile}){return <><PageTitle eyebrow="Конфигурация" title="Настройки прототипа" description="Параметры профилей хранятся на backend и применяются независимыми расчётными движками"/><div className="settings-grid"><article className="card settings-card"><span className="icon-chip blue"><SlidersHorizontal/></span><h2>Веса Extended</h2><p>Веса блоков выбранного профиля {profile?.profile_id}.</p>{Object.entries(profile?.block_weights??{}).map(([key,value])=><div className="weight-row" key={key}><span>{key}</span><Progress value={value}/><b>{formatPercent(value)}</b></div>)}<small>Локальные веса метрик задаются в JSON-профиле и проверяются backend при загрузке.</small></article><article className="card settings-card"><span className="icon-chip pale"><FileText/></span><h2>Профиль ФСТЭК</h2><p>Отдельный набор из 16 частных показателей по Методике КЗИ от 11.11.2025.</p><div className="setting-status"><CheckCircle2/>Нормативный расчёт отделён</div><small>Специальные события, приводящие к обнулению групп, не выводятся автоматически без отдельной доказательной фиксации.</small></article><article className="card settings-card"><span className="icon-chip pale"><Database/></span><h2>Хранилище</h2><p>SQLite с изолированным repository-слоем.</p><div className="setting-status"><CheckCircle2/>Подключено и готово</div><small>Repository можно заменить реализацией PostgreSQL без изменения расчётного ядра.</small></article></div></>}

export function ObjectsList({objects,selectedId,select,open}:{
 objects:KiiObject[];selectedId:number;select:(id:number)=>void;open:()=>void
}){
 return <>
  <PageTitle eyebrow="Контур исследования" title="Объекты" description="Выберите объект для расчёта, просмотра метрик и истории."/>
  <div className="object-list">
   {objects.map(object=>{
     const active=object.id===selectedId
     return <article className="card object-list-card" key={object.id}>
      <span className="object-icon"><Building2/></span>
      <div>
       <h2>{object.name}</h2>
       <p>{object.type}</p>
       <div><span><Box size={14}/>{object.environment}</span><span><Network size={14}/>Сегментов {object.segments.length}</span></div>
      </div>
      {active&&<span className="tag green">Выбран</span>}
      <button className="btn secondary" onClick={active?open:()=>select(object.id)} aria-label={active?`Карточка ${object.name}`:`Выбрать ${object.name}`}>
       {active?'Карточка':'Выбрать'}<ArrowRight size={15}/>
      </button>
     </article>
   })}
  </div>
 </>
}
