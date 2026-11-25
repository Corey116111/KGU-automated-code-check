import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import apiClient from '../api/client';

export default function TaskConstructor() {
  const navigate = useNavigate();
  
  const [title, setTitle] = useState('');
  const [topic, setTopic] = useState('Массивы');
  const [difficulty, setDifficulty] = useState('Easy');
  const [statement, setStatement] = useState('');
  const [timeLimit, setTimeLimit] = useState(2);
  const [memLimit, setMemLimit] = useState(256);
  const [isSaving, setIsSaving] = useState(false);
  const [testCases, setTestCases] = useState([{ input_data: '', expected_output: '' }]);

  const handleSave = async () => {
    if (!title || !statement) {
      alert("Заполните название и условие задачи!");
      return;
    }

    setIsSaving(true);
    try {
      const newTaskData = {
        title: title,
        topic: topic,
        difficulty: difficulty,
        description: statement, 
        time_limit: Number(timeLimit),
        memory_limit: Number(memLimit)
      };

      console.log("Отправляем на бэкенд:", newTaskData);
      
      const created = await apiClient.createTasks(newTaskData);
      for (const test of testCases) {
        if (test.input_data.trim() || test.expected_output.trim()) {
          await apiClient.createTestCase(created.task_id, { ...test, is_public: true });
        }
      }
      
      alert("Задача успешно создана!");
      navigate('/'); 
    } catch (error) {
      console.error("Ошибка при создании задачи:", error);
      alert("Ошибка при сохранении. Проверьте консоль (F12) и запущен ли Python.");
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <>
      <h1>Конструктор задачи</h1>
      <div className="grid cols-2">
        <div className="card">
          <h3>Основное</h3>
          
          <label className="muted">Название</label>
          <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Например: Сумма двух чисел" />

          <label className="muted" style={{ display: 'block', marginTop: 12 }}>Тема</label>
          <select value={topic} onChange={(e) => setTopic(e.target.value)}>
            <option>Массивы</option><option>Списки</option><option>Графы</option>
            <option>ДП</option><option>Строки</option><option>SQL</option>
          </select>

          <label className="muted" style={{ display: 'block', marginTop: 12 }}>Сложность</label>
          <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
            <option value="Easy">Easy</option>
            <option value="Medium">Medium</option>
            <option value="Hard">Hard</option>
          </select>

          <label className="muted" style={{ display: 'block', marginTop: 12 }}>Time Limit (сек)</label>
          <input type="number" value={timeLimit} onChange={(e) => setTimeLimit(Number(e.target.value))} />

          <label className="muted" style={{ display: 'block', marginTop: 12 }}>Memory Limit (МБ)</label>
          <input type="number" value={memLimit} onChange={(e) => setMemLimit(Number(e.target.value))} />
        </div>

        <div className="card">
          <h3>Условие</h3>
          <textarea 
            style={{ minHeight: 260 }} 
            value={statement} 
            onChange={(e) => setStatement(e.target.value)} 
            placeholder="Опишите условие задачи..."
          />
          <h3 style={{ marginTop: 24 }}>Тест-кейсы</h3>
          {testCases.map((test, index) => <div className="card" key={index} style={{ marginBottom: 12 }}>
            <strong>Тест {index + 1}</strong>
            <label className="muted" style={{ display: 'block', marginTop: 8 }}>Входные данные</label>
            <textarea value={test.input_data} onChange={e => setTestCases(list => list.map((item, i) => i === index ? { ...item, input_data: e.target.value } : item))} placeholder="Например: 2 3" />
            <label className="muted" style={{ display: 'block', marginTop: 8 }}>Ожидаемый ответ</label>
            <textarea value={test.expected_output} onChange={e => setTestCases(list => list.map((item, i) => i === index ? { ...item, expected_output: e.target.value } : item))} placeholder="Например: 5" />
            {testCases.length > 1 && <button className="btn secondary" style={{ marginTop: 8 }} onClick={() => setTestCases(list => list.filter((_, i) => i !== index))}>Удалить тест</button>}
          </div>)}
          <div style={{ marginTop: 12, display: 'flex', gap: '10px' }}>
            <button className="btn" onClick={handleSave} disabled={isSaving}>
              {isSaving ? 'Сохранение...' : 'Сохранить задачу'}
            </button>
            <button className="btn secondary" type="button" onClick={() => setTestCases(list => [...list, { input_data: '', expected_output: '' }])}>Добавить тест-кейс</button>
          </div>
        </div>
      </div>
    </>
  );
}
