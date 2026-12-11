<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { apiRequest } from "../api";

const router = useRouter();
const name = ref("");
const email = ref("");
const password = ref("");
const error = ref("");
const loading = ref(false);

async function submitRegister() {
  error.value = "";
  loading.value = true;
  try {
    await apiRequest("/api/v1/auth/register", {
      method: "POST",
      body: JSON.stringify({
        name: name.value.trim(),
        email: email.value.trim(),
        password: password.value,
      }),
    });
    router.push("/login");
  } catch (err) {
    error.value = err.message;
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <div class="card auth-card">
    <h2>Create Account</h2>
    <div v-if="error" class="alert alert-error">{{ error }}</div>

    <form @submit.prevent="submitRegister">
      <div class="field">
        <label for="reg-name">Full Name</label>
        <input id="reg-name" v-model="name" type="text" required />
      </div>
      <div class="field">
        <label for="reg-email">Email</label>
        <input id="reg-email" v-model="email" type="email" required />
      </div>
      <div class="field">
        <label for="reg-password">Password (min 8 characters)</label>
        <input id="reg-password" v-model="password" type="password" minlength="8" required />
      </div>
      <button class="btn" type="submit" :disabled="loading">
        {{ loading ? "Registering..." : "Register" }}
      </button>
    </form>

    <p class="muted" style="margin-top: 1rem">
      Already have an account? <RouterLink to="/login" style="color: #38bdf8">Login</RouterLink>
    </p>
  </div>
</template>