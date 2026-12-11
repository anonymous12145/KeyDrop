<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { apiRequest } from "../api";
import { setCurrentUser } from "../auth";

const router = useRouter();
const email = ref("");
const password = ref("");
const error = ref("");
const loading = ref(false);

async function submitLogin() {
  error.value = "";
  loading.value = true;
  try {
    const user = await apiRequest("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({
        email: email.value.trim(),
        password: password.value,
      }),
    });
    setCurrentUser(user);
    router.push("/vault");
  } catch (err) {
    error.value = err.message;
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <div class="card auth-card">
    <h2>Sign In to KeyDrop</h2>
    <div v-if="error" class="alert alert-error">{{ error }}</div>

    <form @submit.prevent="submitLogin">
      <div class="field">
        <label for="login-email">Email</label>
        <input id="login-email" v-model="email" type="email" required />
      </div>
      <div class="field">
        <label for="login-password">Password</label>
        <input id="login-password" v-model="password" type="password" required />
      </div>
      <button class="btn" type="submit" :disabled="loading">
        {{ loading ? "Signing in..." : "Login" }}
      </button>
    </form>

    <p class="muted" style="margin-top: 1rem">
      Need an account? <RouterLink to="/register" style="color: #38bdf8">Register</RouterLink>
    </p>
  </div>
</template>