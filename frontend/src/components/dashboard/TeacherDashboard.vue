<script setup>
const submissions = [
  {
    student: 'Алексей Иванов',
    task: 'Лабораторная работа №6',
    group: 'ИБ-21',
    date: '28 дек, 12:40',
    status: 'На проверку',
  },
  {
    student: 'Елена Смирнова',
    task: 'Лабораторная работа №6',
    group: 'ИБ-21',
    date: '28 дек, 11:15',
    status: 'На проверку',
  },
  {
    student: 'Михаил Петров',
    task: 'Тест 3: Алгоритмы',
    group: 'ИБ-22',
    date: '27 дек, 19:30',
    status: 'Проверено (4/5)',
  },
  {
    student: 'Анна Кузнецова',
    task: 'Проект, этап 1',
    group: 'ИБ-21',
    date: '27 дек, 17:05',
    status: 'На проверку',
  },
  {
    student: 'Дмитрий Волков',
    task: 'Практика №4',
    group: 'ИБ-23',
    date: '26 дек, 15:20',
    status: 'Проверено (5/5)',
  },
]
</script>

<template>
  <section class="dashboard-grid">
    <Card class="metric-card"
      ><template #content
        ><b>Создано заданий</b><strong>24</strong><small>18 активных • 6 в архиве</small></template
      ></Card
    >
    <Card class="metric-card"
      ><template #content
        ><b>Количество групп</b><strong>6</strong><small>148 студентов всего</small></template
      ></Card
    >
    <Card class="metric-card"
      ><template #content
        ><b>Ожидают проверки</b><strong>15</strong
        ><small>Критичных: 4 (срок сегодня)</small></template
      ></Card
    >
    <Card class="actions-card"
      ><template #content
        ><Button label="Создать задание" icon="pi pi-plus" class="primary" /><Button
          label="Открыть журнал"
          icon="pi pi-book"
          outlined /><Button
          label="Управление заданиями"
          icon="pi pi-sliders-h"
          outlined /></template
    ></Card>
    <Card class="results-card"
      ><template #title>Последние отправки студентов</template
      ><template #content>
        <DataTable
          :value="submissions"
          class="dashboard-table teacher-table"
          size="small"
          responsive-layout="scroll"
        >
          <Column field="student" header="Студент" /><Column field="task" header="Задание" /><Column
            field="group"
            header="Группа"
          /><Column field="date" header="Дата" /><Column field="status" header="Статус" />
        </DataTable> </template
    ></Card>
    <Card class="deadlines-card"
      ><template #title>Задания, ожидающие проверки</template
      ><template #content>
        <div class="deadline">
          <b>Лабораторная работа №6</b
          ><small>ИБ-21 • 9 решений • <span class="danger">Срок: сегодня</span></small>
        </div>
        <div class="deadline">
          <b>Проект по базам данных, этап 1</b><small>ИБ-21 • 4 решения • Срок: 29 дек</small>
        </div>
        <div class="deadline">
          <b>Тест 3: Алгоритмы и структуры</b><small>ИБ-22 • 2 решения • Срок: 30 дек</small>
        </div>
        <div class="deadline">
          <b>Практическая работа №4</b><small>ИБ-23 • 1 решение • Срок: 31 дек</small>
        </div>
      </template></Card
    >
  </section>
</template>
