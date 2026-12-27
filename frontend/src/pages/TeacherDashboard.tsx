import { useRef, useState } from 'react';
import { Download, Upload } from 'lucide-react';
import { languages, loadBank, message, toDraft } from '../api/client';
import type { Task } from '../types';

export function BankActions({list,reload}:{list:Task[];reload:()=>void}) {
  const input = useRef<HTMLInputElement>(null);
  const [busy,setBusy] = useState(false);
  async function download() {
    try {
      const all = await languages();
      const items = list.map(t => toDraft(t, all));
      const link = document.createElement('a');
      link.href = URL.createObjectURL(new Blob([JSON.stringify(items,null,2)], {type:'application/json'}));
      link.download = 'kgu-tasks.json';
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href),1000);
    } catch(e) {alert(message(e));}
  }
  async function upload(file:File) {
    setBusy(true);
    try {
      const raw = JSON.parse(await file.text());
      if (!Array.isArray(raw) || !raw.length) throw new Error('В файле нет заданий');
      const items = raw.map(item => {
        if (typeof item?.title !== 'string' || !Array.isArray(item.test_cases)) throw new Error('Ошибка формата банка заданий');
        return {...item, test_cases:item.test_cases.filter((c:unknown) => {
          if (!c || typeof c !== 'object' || !('input_data' in c) || !('expected_output' in c)) throw new Error('Ошибка формата теста');
          return c.input_data !== '' || c.expected_output !== '';
        })};
      }).filter(item => item.test_cases.length);
      if (!items.length) throw new Error('В файле нет заданий с заполненными тестами');
      const duplicate = items.some(item => list.some(t => t.discipline_id===(item.discipline_id ?? 'programming') &&
        t.title.toLowerCase()===item.title.toLowerCase()));
      const copies = duplicate && confirm('Названия уже есть в банке. ОК — создать копии, Отмена — пропустить совпадения.');
      const result = await loadBank(items,copies);
      reload();
      alert('Добавлено: '+result.created+'. Совпадений пропущено: '+result.skipped+'. Без тестов пропущено: '+(raw.length-items.length));
    } catch(e) {alert(e instanceof SyntaxError ? 'Нужен JSON-файл банка заданий' : message(e));}
    finally {setBusy(false);}
  }
  return <>
    <input hidden ref={input} type="file" accept=".json" onChange={e => {
      const file = e.target.files?.[0];
      if (file) upload(file);
      e.target.value = '';
    }}/>
    <button disabled={busy} onClick={() => input.current?.click()}><Upload/>Импорт</button>
    <button disabled={!list.length} onClick={download}><Download/>Экспорт</button>
  </>;
}
