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
      ><template #content>
        <Button
          label="Перейти к заданиям"
          icon="pi pi-arrow-right"
          icon-pos="right"
          class="primary"
        />
        <Button label="Открыть мой журнал" icon="pi pi-book" outlined />
        <Button label="История решений" icon="pi pi-history" outlined /> </template
    ></Card>
    <Card class="results-card"
      ><template #title>Последние результаты</template
      ><template #content>
        <table>
          <thead>
            <tr>
              <th>Наименование</th>
              <th>Оценка</th>
              <th>Дата</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>Математический анализ — Практика №6</td>
              <td><i class="ok" />5 / 5</td>
              <td>24 дек</td>
            </tr>
            <tr>
              <td>Программирование на Python — Лаб №4</td>
              <td><i class="ok" />4.5 / 5</td>
              <td>22 дек</td>
            </tr>
            <tr>
              <td>Дискретная математика — Тест 2</td>
              <td><i />4 / 5</td>
              <td>19 дек</td>
            </tr>
            <tr>
              <td>Алгоритмы и структуры данных — ДЗ 3</td>
              <td><i class="ok" />5 / 5</td>
              <td>17 дек</td>
            </tr>
          </tbody>
        </table>
      </template></Card
    >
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
