<script setup>
import { ref } from 'vue'

import Button from 'primevue/button'
import IconField from 'primevue/iconfield'
import InputIcon from 'primevue/inputicon'
import InputText from 'primevue/inputtext'

import BrandLogo from '@/components/BrandLogo.vue'

import { useAuthStore } from '@/stores/auth'
import { useRouter } from 'vue-router'

const username = ref('')
const password = ref('')
const authUser = useAuthStore()
const router = useRouter()

const handleLogin = async () => {
  await authUser.login(username.value, password.value)
  await router.replace({
    name: 'dashboard',
  })
}
</script>
<template>
  <main class="login-page">
    <section class="login-card" aria-labelledby="login-title">
      <div class="login-heading">
        <BrandLogo />

        <div class="login-heading-copy">
          <h1 id="login-title">Добро пожаловать</h1>
        </div>
      </div>

      <form class="login-form" @submit.prevent="handleLogin">
        <div class="login-fields">
          <IconField class="login-field">
            <InputIcon class="pi pi-user" />
            <InputText
              id="username"
              v-model="username"
              type="text"
              name="username"
              autocomplete="username"
              placeholder="Логин"
              class="login-input"
              required
            />
          </IconField>

          <IconField class="login-field">
            <InputIcon class="pi pi-lock" />
            <InputText
              id="password"
              v-model="password"
              type="password"
              name="password"
              autocomplete="current-password"
              placeholder="Пароль"
              class="login-input"
              required
            />
          </IconField>
        </div>

        <Button type="submit" label="Войти" class="login-submit" />
      </form>
    </section>
  </main>
</template>
