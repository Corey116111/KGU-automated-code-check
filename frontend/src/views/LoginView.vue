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

<style scoped>
.login-page {
  display: flex;
  min-height: calc(100vh - 84px);
  align-items: center;
  justify-content: center;
  padding: 3.5rem 1.5rem;
  overflow: hidden;
  background-color: #ffffff;
  background-image:
    radial-gradient(ellipse 42rem 30rem at 5% 16%, rgb(219 234 254 / 42%), transparent 70%),
    radial-gradient(ellipse 46rem 32rem at 96% 86%, rgb(224 242 254 / 48%), transparent 72%),
    linear-gradient(135deg, #ffffff 0%, #fbfdff 48%, #f1f8ff 100%);
  background-position: center;
  background-size: cover;
}

.login-card {
  display: flex;
  width: min(100%, 800px);
  flex-direction: column;
  align-items: center;
  gap: 3rem;
  padding: 3.25rem 5.5rem 3.05rem;
  border: 1px solid rgb(191 219 254 / 70%);
  border-radius: 17px;
  background: rgb(255 255 255 / 82%);
  box-shadow: 0 24px 80px rgb(30 64 175 / 10%);
  backdrop-filter: blur(28px);
}

.login-heading {
  display: flex;
  width: 100%;
  flex-direction: column;
  align-items: center;
  gap: 1rem;
  color: #14213d;
  text-align: center;
}

.login-logo {
  width: 3.65rem;
  height: 3.65rem;
  color: #2563eb;
}

.login-heading-copy {
  display: flex;
  width: 100%;
  flex-direction: column;
  gap: 0.5rem;
}

.login-heading h1 {
  margin: 0;
  color: #14213d;
  font-size: 2rem;
  font-weight: 500;
  letter-spacing: -0.035em;
  line-height: 1.2;
}

.login-heading p {
  margin: 0;
  color: #64748b;
  font-size: 1rem;
  line-height: 1.5;
}

.login-link {
  color: #2563eb;
  cursor: pointer;
  text-decoration: underline;
  text-underline-offset: 0.15em;
  transition: color 160ms ease;
}

.login-link:hover {
  color: #1d4ed8;
}

.login-form {
  display: flex;
  width: 100%;
  flex-direction: column;
  align-items: center;
  gap: 2rem;
}

.login-fields {
  display: flex;
  width: 100%;
  flex-direction: column;
  gap: 1.5rem;
}

:deep(.login-field.p-iconfield) {
  display: block;
  width: 100%;
}

:deep(.login-field .p-inputicon) {
  color: #94a3b8;
}

:deep(.login-input.p-inputtext) {
  width: 100%;
  min-height: 2.7rem;
  padding: 0.65rem 1rem 0.65rem 2.45rem;
  border: 1px solid #cbd5e1;
  border-radius: 999px;
  outline: none;
  background: #ffffff;
  color: #14213d;
  font: inherit;
  box-shadow: 0 2px 6px rgb(3 7 18 / 10%);
  transition:
    border-color 160ms ease,
    background-color 160ms ease,
    box-shadow 160ms ease;
}

:deep(.login-input.p-inputtext::placeholder) {
  color: #94a3b8;
}

:deep(.login-input.p-inputtext:hover) {
  border-color: #93c5fd;
  background: #ffffff;
}

:deep(.login-input.p-inputtext:focus) {
  border-color: #2563eb;
  background: #ffffff;
  box-shadow: 0 0 0 3px rgb(37 99 235 / 14%);
}

:deep(.login-submit.p-button) {
  width: 100%;
  min-height: 2.7rem;
  border: 1px solid #2563eb;
  border-radius: 999px;
  background: #2563eb;
  color: #ffffff;
  font-weight: 600;
  box-shadow: none;
  transition:
    background-color 160ms ease,
    border-color 160ms ease;
}

:deep(.login-submit.p-button:hover) {
  border-color: #1d4ed8;
  background: #1d4ed8;
}

:deep(.login-submit.p-button:focus-visible) {
  outline: 2px solid #1d4ed8;
  outline-offset: 3px;
}

.forgot-link {
  font-size: 1rem;
}

@media (max-width: 700px) {
  .login-page {
    min-height: calc(100vh - 72px);
    padding: 2rem 1rem;
  }

  .login-card {
    gap: 2.25rem;
    padding: 2.5rem 1.5rem;
  }
}

@media (prefers-reduced-motion: reduce) {
  .login-link,
  :deep(.login-input.p-inputtext),
  :deep(.login-submit.p-button) {
    transition: none;
  }
}
</style>
