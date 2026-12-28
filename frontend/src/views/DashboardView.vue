<script setup>
import { computed } from 'vue'
import { useAuthStore } from '@/stores/auth'
import AdminDashboard from '@/components/dashboard/AdminDashboard.vue'
import StudentDashboard from '@/components/dashboard/StudentDashboard.vue'
import TeacherDashboard from '@/components/dashboard/TeacherDashboard.vue'

const authStore = useAuthStore()
const dashboards = {
  student: StudentDashboard,
  teacher: TeacherDashboard,
  admin: AdminDashboard,
}
const dashboardComponent = computed(() => dashboards[authStore.user?.role])
</script>

<template>
  <main class="dashboard-page">
    <component :is="dashboardComponent" />
  </main>
</template>
