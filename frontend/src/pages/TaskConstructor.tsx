import { FormEvent, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { Plus, Trash2 } from 'lucide-react';
import { deadline, difficulty, disciplines, languages, message, save, task, toDraft, useData } from '../api/client';
import type { Discipline, Draft, Example, Language, Task } from '../types';

function blank():Example {
  return {input_data:'',expected_output:'',is_public:true};
}

export default function TaskConstructor() {
  const {id} = useParams();
  const {data,error,reload} = useData(() => Promise.all([languages(),id ? task(id) : Promise.resolve(undefined),disciplines()]));
  if (error) return <p role="alert">{error} <button onClick={reload}>Повторить</button></p>;
  if (!data) return <p>Загружаем редактор…</p>;
  if (!data[2].length) return <div className="empty">Чтобы создавать задания, попросите администратора закрепить за вами группу и дисциплину.</div>;
  return <Editor all={data[0]} original={data[1]} subjects={data[2]}/>;
}

function Editor({all,original,subjects}:{all:Language[];original?:Task;subjects:Discipline[]}) {
  const navigate = useNavigate();
  const [draft,setDraft] = useState<Draft>(() => original ? {
    ...toDraft(original,all),
    language_codes: all.filter(language => !original.allowed_languages.length ||
      original.allowed_languages.some(allowed => allowed.code === language.code)).map(language => language.code),
  } : {
    discipline_id:subjects[0].discipline_id,title:'',topic:'',difficulty:'Easy',description:'',time_limit:2,memory_limit:256,
    archived:false,language_codes:['python'],test_cases:[blank()],
  });
  const [error,setError] = useState('');
  const [busy,setBusy] = useState(false);
  function update(patch:Partial<Draft>) {
    setDraft(current => ({...current,...patch}));
  }
  function changeCase(index:number,patch:Partial<Example>) {
    update({test_cases:draft.test_cases.map((c,i) => i===index ? {...c,...patch} : c)});
  }
  async function persist(e: FormEvent) {
    e.preventDefault();
    if (!draft.title.trim() || !draft.topic.trim() || !draft.description.trim()) return setError('Заполните название, тему и условие.');
    if (!draft.language_codes.length) return setError('Выберите хотя бы один язык.');
    if (!draft.test_cases.length) return setError('Добавьте хотя бы один тест.');
    if (draft.test_cases.some(t => !t.input_data && !t.expected_output)) return setError('Заполните или удалите пустые тесты.');
    if (original && deadline(original)>Date.now() && !confirm('Изменения затронут действующие назначения. Сохранить?')) return;
    setBusy(true);
    try {
      await save(draft,original?.task_id);
      navigate('/teacher');
    } catch (e) {setError(message(e));}
    finally {setBusy(false);}
  }
  return <form className="editor" onSubmit={persist}>
    <h1>{original ? 'Редактирование задания' : 'Новое задание'}</h1>
    <fieldset disabled={busy}>
      <div className="columns">
        <div className="stack">
          <label>Название<input required maxLength={200} value={draft.title} onChange={e => update({title:e.target.value})}/></label>
          <label>Дисциплина<select required disabled={!!original?.assignments.length} value={draft.discipline_id}
            onChange={e=>update({discipline_id:e.target.value})}>
            {subjects.map(d=><option key={d.discipline_id} value={d.discipline_id}>{d.name}</option>)}
          </select></label>
          <div className="pair">
            <label>Тема<input required maxLength={200} value={draft.topic} onChange={e => update({topic:e.target.value})}/></label>
            <label>Сложность<select value={draft.difficulty} onChange={e => update({difficulty:e.target.value})}>
              {[...new Set([...Object.keys(difficulty),draft.difficulty])].map(d => <option key={d} value={d}>{difficulty[d] || d}</option>)}
            </select></label>
          </div>
          <label>Условие<textarea required rows={10} value={draft.description} onChange={e => update({description:e.target.value})}/></label>
          <div className="pair">
            <label>Время, с<input type="number" min={1} max={20} required value={draft.time_limit || ''} onChange={e => update({time_limit:Number(e.target.value)})}/></label>
            <label>Память, МБ<input type="number" min={1} max={500} required value={draft.memory_limit || ''} onChange={e => update({memory_limit:Number(e.target.value)})}/></label>
          </div>
          <strong>Разрешённые языки</strong>
          {original?.allowed_languages.some(language => !all.some(available => available.code === language.code)) &&
            <p className="muted">У задачи были языки, недоступные в текущей среде. Выберите Python 3 или C# перед сохранением.</p>}
          <div className="checks">{all.map(l => <label key={l.code}><input type="checkbox" checked={draft.language_codes.includes(l.code)}
            onChange={e => update({language_codes:e.target.checked ? [...draft.language_codes,l.code] : draft.language_codes.filter(c=>c!==l.code)})}/>{l.name}</label>)}</div>
        </div>
        <div className="stack">
          <div className="row"><h2>Тесты · {draft.test_cases.length}</h2><button type="button" onClick={() => update({test_cases:[...draft.test_cases,blank()]})}><Plus/>Добавить тест</button></div>
          {draft.test_cases.map((c,i) => <div className="card stack" key={c.test_id || 'draft'+i}>
            <div className="row"><b>Тест {i+1}</b>
              <label className="check"><input type="checkbox" checked={!c.is_public} onChange={e => changeCase(i,{is_public:!e.target.checked})}/>Скрытый</label>
              <button type="button" className="icon danger" title="Удалить тест" onClick={() => update({test_cases:draft.test_cases.filter((_,j)=>i!==j)})}><Trash2/></button>
            </div>
            <div className="pair">
              <label>Входные данные<textarea rows={4} spellCheck={false} value={c.input_data} onChange={e => changeCase(i,{input_data:e.target.value})}/></label>
              <label>Ожидаемый ответ<textarea rows={4} spellCheck={false} value={c.expected_output} onChange={e => changeCase(i,{expected_output:e.target.value})}/></label>
            </div>
            <label>
              Комментарий для студента
              <textarea rows={2} maxLength={2000} value={c.comment ?? ''}
                onChange={e => changeCase(i,{comment:e.target.value})}/>
              <span className="muted">Комментарий виден в отчёте даже у скрытого теста.</span>
            </label>
            {c.test_id && !c.input_data && !c.expected_output && <span className="muted">Пустой тест пропускается. Заполните или удалите его.</span>}
          </div>)}
        </div>
      </div>
      <footer>{error && <span role="alert">{error}</span>}
        <Link className="btn" to="/teacher">Отмена</Link>
        <button className="primary">{busy ? 'Сохраняем…' : 'Сохранить задание'}</button>
      </footer>
    </fieldset>
  </form>;
}
