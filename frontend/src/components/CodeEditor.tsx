import { useState } from 'react';

export default function CodeEditor({value,onChange}:{value:string;onChange:(code:string)=>void}) {
  const [scroll,setScroll] = useState(0);
  return <div className="codebox">
    <div aria-hidden="true" style={{transform:'translateY(-'+scroll+'px)'}}>{value.split('\n').map((_,i) => <div key={i}>{i+1}</div>)}</div>
    <textarea aria-label="Исходный код" wrap="off" spellCheck={false} autoCapitalize="off" placeholder="Введите код"
      value={value} onChange={e => onChange(e.target.value)} onScroll={e => setScroll(e.currentTarget.scrollTop)}
      onKeyDown={e => {
        if (e.key !== 'Tab' || e.shiftKey) return;
        e.preventDefault();
        const field = e.currentTarget;
        const pos = field.selectionStart;
        onChange(value.slice(0,pos)+'    '+value.slice(field.selectionEnd));
        requestAnimationFrame(() => field.setSelectionRange(pos+4,pos+4));
      }}/>
  </div>;
}
