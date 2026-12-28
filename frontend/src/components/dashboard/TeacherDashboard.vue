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
      ><template #content>
        <Button label="Создать задание" icon="pi pi-plus" class="primary" />
        <Button label="Открыть журнал" icon="pi pi-book" outlined />
        <Button label="Управление заданиями" icon="pi pi-sliders-h" outlined /> </template
    ></Card>
    <Card class="results-card"
      ><template #title>Последние отправки студентов</template
      ><template #content>
        <table>
          <thead>
            <tr>
              <th>Студент</th>
              <th>Задание</th>
              <th>Группа</th>
              <th>Дата</th>
              <th>Статус</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>Алексей Иванов</td>
              <td>Лабораторная работа №6</td>
              <td>ИБ-21</td>
              <td>28 дек, 12:40</td>
              <td>На проверку</td>
            </tr>
            <tr>
              <td>Елена Смирнова</td>
              <td>Лабораторная работа №6</td>
              <td>ИБ-21</td>
              <td>28 дек, 11:15</td>
              <td>На проверку</td>
            </tr>
            <tr>
              <td>Михаил Петров</td>
              <td>Тест 3: Алгоритмы</td>
              <td>ИБ-22</td>
              <td>27 дек, 19:30</td>
              <td>Проверено (4/5)</td>
            </tr>
            <tr>
              <td>Анна Кузнецова</td>
              <td>Проект, этап 1</td>
              <td>ИБ-21</td>
              <td>27 дек, 17:05</td>
              <td>На проверку</td>
            </tr>
            <tr>
              <td>Дмитрий Волков</td>
              <td>Практика №4</td>
              <td>ИБ-23</td>
              <td>26 дек, 15:20</td>
              <td>Проверено (5/5)</td>
            </tr>
          </tbody>
        </table>
      </template></Card
    >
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
