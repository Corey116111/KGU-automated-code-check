<script setup>
const results = [
  { name: 'Математический анализ — Практика №6', score: '5 / 5', date: '24 дек', good: true },
  { name: 'Программирование на Python — Лаб №4', score: '4.5 / 5', date: '22 дек', good: true },
  { name: 'Дискретная математика — Тест 2', score: '4 / 5', date: '19 дек', good: false },
  { name: 'Алгоритмы и структуры данных — ДЗ 3', score: '5 / 5', date: '17 дек', good: true },
]
</script>

<template>
  <section class="dashboard-grid">
    <Card class="metric-card"
      ><template #content
        ><b>Доступные задания</b><strong>18</strong><small>Доступно сейчас</small></template
      ></Card
    >
    <Card class="metric-card"
      ><template #content
        ><b>Отправленные решения</b><strong>42</strong><small>из 60</small></template
      ></Card
    >
    <Card class="metric-card"
      ><template #content
        ><b>Текущие оценки</b><strong>4.8 <em>/ 5</em></strong
        ><small>Средний балл</small></template
      ></Card
    >
    <Card class="actions-card"
      ><template #content
        ><Button
          label="Перейти к заданиям"
          icon="pi pi-arrow-right"
          icon-pos="right"
          class="primary" /><Button label="Открыть мой журнал" icon="pi pi-book" outlined /><Button
          label="История решений"
          icon="pi pi-history"
          outlined /></template
    ></Card>
    <Card class="results-card"
      ><template #title>Последние результаты</template
      ><template #content>
        <DataTable
          :value="results"
          class="dashboard-table student-table"
          size="small"
          responsive-layout="scroll"
        >
          <Column field="name" header="Наименование" />
          <Column header="Оценка"
            ><template #body="{ data }"
              ><i :class="{ ok: data.good }" />{{ data.score }}</template
            ></Column
          >
          <Column field="date" header="Дата" />
        </DataTable> </template
    ></Card>
    <Card class="deadlines-card"
      ><template #title>Ближайшие дедлайны</template
      ><template #content>
        <div class="deadline">
          <b>Физика: Лабораторная работа №3</b><small class="danger">Сегодня, 23:59</small>
        </div>
        <div class="deadline"><b>Базы данных: Проект, этап 1</b><small>Завтра, 18:00</small></div>
        <div class="deadline"><b>Теория вероятностей: Тест №4</b><small>31 дек, 23:59</small></div>
        <div class="deadline"><b>Иностранный язык: Эссе</b><small>4 янв, 12:00</small></div>
      </template></Card
    >
  </section>
</template>
