import { CircleCheck } from 'lucide-react';
import type { JournalRules, Progress } from '../types';

const plurals = new Intl.PluralRules('ru');

function amount(value: number, mode: JournalRules['mode']) {
  const form = plurals.select(value);
  const units = mode === 'credit' ? ['зачёт', 'зачёта', 'зачётов'] : ['балл', 'балла', 'баллов'];
  return value + ' ' + units[form === 'one' ? 0 : form === 'few' ? 1 : 2];
}

export default function ProgressSummary({data}: {data: Progress}) {
  const label = data.threshold === null ? 'Принято работ' : data.mode === 'credit' ? 'Зачёты' : 'Баллы';
  return <>
    <div>
      <div className="row">
        <span>{label}</span>
        <strong>{data.total} из {data.maximum}</strong>
      </div>
      {data.maximum > 0 && <progress aria-label={label + ' · ' + data.name}
        className={data.eligible ? 'qualified' : ''} value={data.total} max={data.maximum}/>}
    </div>
    {data.threshold === null ? <span className="muted">Правила автомата не заданы</span> :
      <div>
        {data.eligible ? <strong className="actions ok"><CircleCheck/>Выходит на автомат</strong> :
          <strong>До автомата ещё {amount(data.threshold - data.total, data.mode)}</strong>}
        <div className={data.threshold > data.maximum ? 'danger' : 'muted'}>
          Порог — {amount(data.threshold, data.mode)}
          {data.threshold > data.maximum && ' · Выше доступного максимума'}
        </div>
      </div>}

  </>;
}
