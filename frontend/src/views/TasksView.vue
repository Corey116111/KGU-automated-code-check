<script setup>
const tasks = [
  {
    id: 1,
    title: 'Лабораторная работа №3: Алгоритмы сортировки',
    topic: 'Сортировка массивов',
    teacher: 'Смирнов А. В.',
    discipline: 'Алгоритмы и структуры данных',
    difficulty: 'Средняя',
    languages: 'C++, Python, Java',
    deadline: '15 мая, 23:59',
  },
  {
    id: 2,
    title: 'Практическое задание: Анализ данных',
    topic: 'Статистическая обработка',
    teacher: 'Петрова Е. Н.',
    discipline: 'Теория вероятностей',
    difficulty: 'Легкая',
    languages: 'Python, R',
    deadline: '18 мая, 18:00',
  },
  {
    id: 3,
    title: 'Курсовой проект: Веб-приложение',
    topic: 'Клиент-серверная архитектура',
    teacher: 'Иванов И. И.',
    discipline: 'Веб-разработка',
    difficulty: 'Высокая',
    languages: 'JavaScript, TypeScript, Python',
    deadline: '25 мая',
  },
  {
    id: 4,
    title: 'Домашнее задание №4: Рекурсия и графы',
    topic: 'Обход в ширину и глубину',
    teacher: 'Сидоров Д. С.',
    discipline: 'Дискретная математика',
    difficulty: 'Средняя',
    languages: 'C++, Python',
    deadline: '30 мая, 23:59',
  },
]

const topicOptions = ['Все темы', 'Алгоритмы', 'Анализ данных', 'Веб-разработка']
const difficultyOptions = ['Любая сложность', 'Легкая', 'Средняя', 'Высокая']
const disciplineOptions = ['Все дисциплины', 'Алгоритмы и структуры данных', 'Теория вероятностей']
const languageOptions = ['Все языки', 'C++', 'Python', 'JavaScript']
</script>

<template>
  <main class="tasks-page">
    <section class="tasks-shell" aria-labelledby="tasks-title">
      <div class="tasks-toolbar">
        <IconField class="tasks-search">
          <InputIcon class="pi pi-search" />
          <InputText aria-label="Поиск по названию" placeholder="Поиск по названию..." />
        </IconField>

        <span class="tasks-toolbar-divider" aria-hidden="true" />

        <Select
          :options="topicOptions"
          aria-label="Фильтр по теме"
          class="tasks-filter"
          placeholder="Тема"
        />
        <Select
          :options="difficultyOptions"
          aria-label="Фильтр по сложности"
          class="tasks-filter"
          placeholder="Сложность"
        />
        <Select
          :options="disciplineOptions"
          aria-label="Фильтр по дисциплине"
          class="tasks-filter tasks-filter-discipline"
          placeholder="Дисциплина"
        />
        <Select
          :options="languageOptions"
          aria-label="Фильтр по языку"
          class="tasks-filter"
          placeholder="Язык"
        />
        <Button
          aria-label="Дополнительные фильтры"
          class="tasks-filter-button"
          icon="pi pi-filter"
          outlined
          rounded
          type="button"
        />
      </div>

      <h1 id="tasks-title" class="tasks-title">Задания</h1>

      <div class="tasks-list">
        <button
          v-for="task in tasks"
          :key="task.id"
          class="task-card"
          type="button"
          :aria-label="`Открыть задание: ${task.title}`"
        >
          <strong class="task-card-title">{{ task.title }}</strong>
          <div class="task-card-details">
            <span><b>Тема:</b> {{ task.topic }}</span>
            <span><b>Преподаватель:</b> {{ task.teacher }}</span>
            <span><b>Сложность:</b> {{ task.difficulty }}</span>
            <span><b>Дисциплина:</b> {{ task.discipline }}</span>
            <span><b>Разрешенные языки:</b> {{ task.languages }}</span>
            <span class="task-card-deadline"><b>Дедлайн:</b> {{ task.deadline }}</span>
          </div>
        </button>
      </div>
    </section>
  </main>
</template>
